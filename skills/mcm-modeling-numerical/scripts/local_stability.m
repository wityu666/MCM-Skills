function out = local_stability(A,clock_type,residual,residual_tol,margin_tol)
%LOCAL_STABILITY Inspect the spectrum at an independently checked equilibrium.
% 'continuous' takes the vector field Jacobian; 'discrete' the step derivative.
% Residual is the scaled norm of f(x*) or F(x*)-x*, respectively.
    narginchk(4,5);
    if nargin<5
        margin_tol = 1e-8;
    end
    if ~ischar(clock_type) || ~isrow(clock_type) || ...
            ~any(strcmp(clock_type,{'continuous','discrete'}))
        error('stability:time','Use continuous or discrete.');
    end
    if ~isnumeric(A) || isempty(A) || ~ismatrix(A) || ~isreal(A) || ...
            size(A,1)~=size(A,2) || any(~isfinite(A(:)))
        error('stability:matrix','Use a finite real square matrix.');
    end
    args = {residual,residual_tol,margin_tol};
    for k=1:numel(args)
        v = args{k};
        if ~isnumeric(v) || ~isscalar(v) || ~isreal(v) || ~isfinite(v) || v<0
            error('stability:scale','Expected nonnegative finite scalar.');
        end
    end
    out = struct('time',clock_type,'residual',double(residual), ...
        'residual_tol',double(residual_tol),'margin_tol',double(margin_tol), ...
        'status','RESIDUAL_TOO_LARGE','margin',NaN,'eigenbasis_condition',NaN);
    if out.residual>out.residual_tol
        return
    end
    A = full(double(A));
    out.status = 'INCONCLUSIVE_NUMERICS';
    try
        [V,D] = eig(A);
        kappa = cond(V);
    catch err
        if ~contains(lower(err.message),'converg')
            rethrow(err);
        end
        return
    end
    z = diag(D);
    if ~isfinite(kappa) || any(~isfinite(z))
        return
    end
    out.eigenbasis_condition = kappa;
    if strcmp(clock_type,'continuous')
        gap = -max(real(z));
    else
        gap = 1-max(abs(z));
    end
    if ~isfinite(gap)
        return
    end
    out.margin = gap;
    guard = 32*size(A,1)*eps*max(1,norm(A,inf))*kappa;
    if kappa>=1/sqrt(eps) || ~isfinite(guard)
        return
    elseif abs(gap)<=max(out.margin_tol,guard)
        out.status = 'INCONCLUSIVE_BOUNDARY';
    elseif gap>0
        out.status = 'LOCALLY_ASYMPTOTICALLY_STABLE';
    else
        out.status = 'UNSTABLE';
    end
end
