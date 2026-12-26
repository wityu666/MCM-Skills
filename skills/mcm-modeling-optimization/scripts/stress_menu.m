function out = stress_menu(cost, margins, scales, budget)
% One-based rows. margins(scenario, candidate, constraint) must be nonnegative.
validateattributes(cost,{'numeric'},{'real','finite','nonnegative','vector','nonempty'});
validateattributes(margins,{'numeric'},{'real','finite','nonempty'});
c = double(cost(:)).'; x = double(margins);
assert(ndims(x)<=3 && size(x,2)==numel(c),'Expected scenario by candidate by constraint.');
if nargin<3 || isempty(scales), scales=ones(1,size(x,3)); end
validateattributes(scales,{'numeric'},{'real','finite','positive','vector','numel',size(x,3)});
if nargin<4
    allowed = true(size(c));
else
    validateattributes(budget,{'numeric'},{'real','finite','nonnegative','scalar'});
    allowed = c<=double(budget);
end
scaled = bsxfun(@rdivide,x,reshape(double(scales),1,1,[]));
assert(all(isfinite(scaled(:))) && ~any(scaled(:)==0 & x(:)~=0),'Rescale margins.');
slack = min(scaled,[],3);
ok = bsxfun(@and,all(x>=0,3),allowed);
fixed = all(ok,1);
[worst,where] = min(slack,[],1);
eligible = repmat(c,size(x,1),1);
eligible(~ok) = Inf;
bounds = min(eligible,[],2); bounds(~isfinite(bounds)) = NaN;
minimum = NaN; cheap=[]; safe=[];
if any(fixed)
    minimum = min(c(fixed));
    cheap = find(fixed & c==minimum);
    safe = find(fixed & worst==max(worst(fixed)));
end
out = struct('feasible',fixed,'passed',sum(ok,1),'worst_slack',worst,'worst_scenario',where, ...
    'min_cost_rows',cheap,'max_slack_rows',safe,'min_cost',minimum,'scenario_bounds',bounds);
end
