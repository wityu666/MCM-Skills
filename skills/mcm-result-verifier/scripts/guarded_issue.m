function out=guarded_issue(clock,actual,paths,names,plan,current,proposed,h,origin,minimum,panel,tol)
%GUARDED_ISSUE Compare matured windows and release a single panel policy.
% clock=[unit group origin inputsKnown finalLabelReleased], actual=n by h.
% names and paths list references, then challenger. The first is fallback.
% plan=[unit group pastOrigin plannedFinalRelease] includes absent units.
% current=[unit group inputsKnown]. Each proposed cell is size(current,1)
% by h, or [] for an entirely absent method. No new labels are accepted.
    narginchk(9,12);
    if nargin<10,minimum=3;end
    if nargin<11,panel=true;end
    if nargin<12,tol=0;end
    validateattributes(h,{'double'},{'real','integer','finite','positive','scalar','<',flintmax});
    validateattributes(origin,{'double'},{'real','integer','finite','scalar'});
    assert(abs(origin)<flintmax && abs(origin+h)<flintmax);
    validateattributes(plan,{'double'},{'finite','integer','real','2d','ncols',4});
    validateattributes(clock,{'double'},{'finite','integer','real','2d','ncols',5});
    validateattributes(current,{'double'},{'finite','nonempty','integer','real','2d','ncols',3});
    assert(all(abs(plan(:))<flintmax) && all(abs(current(:))<flintmax));
    assert(all(plan(:,3)<origin) && all(abs(plan(:,3)+h)<flintmax) && all(plan(:,3)+h<=plan(:,4)));
    assert(size(unique(plan(:,[1 3]),'rows'),1)==size(plan,1));
    assert(numel(unique(current(:,1)))==size(current,1) && all(current(:,3)<=origin));
    groups=[plan(:,1:2);current(:,1:2)];
    assert(size(unique(groups,'rows'),1)==numel(unique(groups(:,1))));
    assert(islogical(panel) && isscalar(panel) && (panel || isscalar(unique(groups(:,1)))));
    [found,j]=ismember(clock(:,1:3),plan(:,1:3),'rows');
    assert(all(found) && all(clock(:,5)>=plan(j,4)) && all(clock(:,5)<=origin));
    ready=plan(:,4)<=origin;
    audit=path_challenge(clock,actual,paths,names,plan(ready,[1 3]),h,origin,minimum,panel,tol);
    k=numel(names);
    assert(iscell(proposed) && isvector(proposed) && numel(proposed)==k);
    missing=false(1,k);
    for i=1:k
        v=proposed{i};
        if i>1 && isa(v,'double') && isequal(size(v),[0 0])
            missing(i)=true;
        else
            validateattributes(v,{'double'},{'finite','real','size',[size(current,1),h]});
        end
    end
    chosen=1; state=audit.status;
    if any(missing)
        state='UNSCORED';
    elseif strcmp(state,'PASS')
        chosen=k;
    end
    out=struct('origin',origin,'horizon',h,'choice',names{chosen},'status',state,'audit',audit, ...
        'missing_current',{names(missing)},'future_steps',[origin+1,origin+h], ...
        'planned',size(plan,1),'pending',sum(~ready),'units',current(:,1),'selected',proposed{chosen});
end
