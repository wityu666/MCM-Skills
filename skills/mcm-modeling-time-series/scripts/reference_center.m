function r=reference_center(references,bounds,primaryLimit)
%REFERENCE_CENTER Minimize worst added absolute error at each lead.
% One reference per row. A scalar optional cap constrains departure from
% the first row only. Other hard baseline limits require path_limits.
    narginchk(1,3);
    if nargin<2,bounds=[0 100];end
    if nargin<3,primaryLimit=[];end
    validateattributes(references,{'double'},{'real','finite','2d','nonempty'});
    validateattributes(bounds,{'double'},{'real','finite','vector','numel',2});
    assert(size(references,1)>=2 && bounds(1)<bounds(2) && isfinite(bounds(2)-bounds(1)));
    assert(all(references(:)>=bounds(1) & references(:)<=bounds(2)));
    first=references(1,:); lo=min(references,[],1); hi=max(references,[],1);
    mid=lo+(hi-lo)/2;
    p=mid;
    if ~isempty(primaryLimit)
        validateattributes(primaryLimit,{'double'},{'real','finite','scalar','nonnegative'});
        p=max(first-primaryLimit,min(first+primaryLimit,mid));
    end
    extra=max(hi-p,p-lo);
    delta=abs(bsxfun(@minus,references,p));
    path=stablemean(delta);
    pen=struct('maximum',max(delta,[],2),'path',path, ...
        'last_block',stablemean(delta(:,max(1,end-4):end)),'terminal',delta(:,end));
    r=struct('status','SCENARIO','path',p','primary_limit',primaryLimit, ...
        'clipped_leads',find(p(:)~=mid(:)),'primary_displacement',abs(first-p)', ...
        'minimum_unconstrained',(hi-lo)'/2,'worst_per_step',extra', ...
        'reference_count',size(references,1),'horizon',numel(first),'penalties',pen, ...
        'worst_fixed_mae',max(path),'mean_step_bound',stablemean(extra), ...
        'worst_terminal',extra(end),'maximum',max(extra));
end
function m=stablemean(x)
    s=max(x,[],2);
    v=s;v(v==0)=1;
    m=s.*mean(bsxfun(@rdivide,x,v),2);
end
