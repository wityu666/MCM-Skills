function out=path_limits(proposal,references,budgets,bounds)
%PATH_LIMITS Bound added absolute error against every declared reference.
% One path per row, one budget per row, all in original units.
% Shortfall shows a common budget increment. No relaxation is applied.
    narginchk(3,4);
    if nargin<4,bounds=[0 100];end
    validateattributes(proposal,{'double'},{'real','vector','finite','nonempty'});
    h=numel(proposal);
    validateattributes(references,{'double'},{'real','finite','nonempty','2d','ncols',h});
    n=size(references,1);
    validateattributes(budgets,{'double'},{'real','vector','finite','nonnegative','numel',n});
    validateattributes(bounds,{'double'},{'real','vector','finite','numel',2});
    lo=bounds(1); hi=bounds(2);
    assert(hi>lo && isfinite(hi-lo) && all(references(:)>=lo & references(:)<=hi));
    lower=max(lo,max(bsxfun(@minus,references,budgets(:)),[],1))';
    upper=min(hi,min(bsxfun(@plus,references,budgets(:)),[],1))';
    short=max(0,.5*(lower-upper)); bad=find(lower>upper);
    out=struct('status','INCOMPATIBLE','lower',lower,'upper',upper,'shortfall',short, ...
        'minimum_common_increase',max(short),'conflict_leads',bad,'horizon',h, ...
        'bounds',bounds(:)','budgets',budgets(:),'path',[],'penalties',[]);
    if ~isempty(bad),return;end
    p=max(lower,min(upper,proposal(:)));
    diff=abs(bsxfun(@minus,references,p'));
    out.status='FEASIBLE'; out.path=p;
    out.penalties=struct('maximum',max(diff,[],2),'path',mean(diff,2), ...
        'last_block',mean(diff(:,max(1,h-4):end),2),'terminal',diff(:,end));
end
