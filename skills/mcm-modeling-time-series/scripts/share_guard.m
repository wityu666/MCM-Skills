function out = share_guard(y,h,bounds,budget,turnover,pointLimit)
%SHARE_GUARD Finite mean absolute error penalty for an annual share path.
% turnover is a fraction of the declared range, not percentage points.
    narginchk(2,6);
    if nargin<6, pointLimit=[]; end
    if ~isempty(pointLimit)
        validateattributes(pointLimit,{'double'},{'real','finite','nonnegative','scalar'});
    end
    if nargin<3, bounds=[0 100]; end
    if nargin<4, budget=6; end
    if nargin<5, turnover=.02; end
    validateattributes(turnover,{'double'},{'real','finite','scalar','>',0,'<=',1});
    assert(~isempty(bounds) && ~isempty(budget));
    out=annual_path(y,h,bounds,budget);
    len=(bounds(2)-bounds(1))*turnover;
    cap=.5*budget*len;
    assert(isfinite(len) && len>0 && isfinite(cap));
    s=out.scale;
    if s<=len
        g=1/(1+(s/len)^2);
    else
        r=(len/s)^2;
        g=r/(1+r);
    end
    out.base_path=out.path; out.base_shrink=out.shrink;
    out.turnover=turnover; out.weight=g;
    out.path=min(bounds(2),max(bounds(1),out.reference+g*(out.path-out.reference)));
    if ~isempty(pointLimit)
        out.path=min(out.reference+pointLimit,max(out.reference-pointLimit,out.path));
        cap=min(cap,pointLimit);
    end
    out.point_limit=pointLimit;
    out.point_bound=max(abs(out.path-out.reference));
    out.shrink=out.shrink*g;
    out.uniform_limit=cap;
    out.mae_penalty_limit=min(cap,g*out.mae_penalty_limit);
    out.mae_penalty_bound=mean(abs(out.path-out.reference));
end
