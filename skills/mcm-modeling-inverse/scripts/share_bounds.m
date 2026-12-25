function out = share_bounds(scores, eliminated, margin)
% One lowest additive score. Indices start at 1. Return a witness per endpoint.
if nargin < 3, margin = 0; end
validateattributes(scores,{'numeric'},{'real','finite','vector','nonempty'});
n = numel(scores);
if n < 2, error('share_bounds:shape','Need at least two participants.'); end
validateattributes(eliminated,{'numeric'},{'real','scalar','finite','integer','>=',1,'<=',n});
validateattributes(margin,{'numeric'},{'real','scalar','finite','nonnegative'});
s = double(scores(:)).'; e = double(eliminated);
others = setdiff(1:n,e);
gaps = (s(e)-s(others))+double(margin);
if any(~isfinite(gaps)), error('share_bounds:range','Rescale public scores.'); end
base = zeros(1,n); base(others) = max(0,gaps);
out = struct('status','INFEASIBLE','lower',[],'upper',[],'lower_witness',[],'upper_witness',[]);
if sum(base) > 1+1e-12, return; end
lo = 0; hi = 1;
for k = 1:60
    t = (lo+hi)/2;
    if t+sum(max(0,t+gaps)) <= 1
        lo = t;
    else
        hi = t;
    end
end
top = zeros(1,n); top(e) = lo; top(others) = max(0,lo+gaps);
rest = max(0,1-sum(base));
lower = repmat(base,n,1); upper = lower;
upper(e,:) = top; lower(e,others(1)) = lower(e,others(1))+rest;
for k = 1:numel(others)
    j = others(k);
    upper(j,j) = upper(j,j)+rest;
    if n==2
        lower(j,:) = top;
    else
        other = others(mod(k,numel(others))+1);
        lower(j,other) = lower(j,other)+rest;
    end
end
w = [lower;upper];
if any(w(:)<0) || any(abs(sum(w,2)-1)>1e-10) || any(any(w(:,others)+1e-10 < w(:,e)+gaps))
    error('share_bounds:witness','Witness verification failed.');
end
out = struct('status','BOUNDED','lower',diag(lower),'upper',diag(upper), ...
             'lower_witness',lower,'upper_witness',upper);
end
