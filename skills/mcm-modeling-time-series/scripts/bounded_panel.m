function out=bounded_panel(history,reference,bounds,delay,memory,weight,changeLimit,absoluteLimit)
%BOUNDED_PANEL Comparable released prefixes and matched reference paths.
% Order both inputs identically. Budget is a bound on the extra absolute
% error relative to this reference, not a forecast confidence interval.
    narginchk(3,8);
    if nargin<4,delay=0;end
    if nargin<5,memory=50;end
    if nargin<6,weight=0.6;end
    if nargin<7,changeLimit=2;end
    if nargin<8,absoluteLimit=[];end
    validateattributes(reference,{'numeric'},{'real','2d','nrows',size(history,1),'nonempty','finite'});
    validateattributes(weight,{'numeric'},{'real','scalar','finite','nonnegative','<=',1});
    validateattributes(changeLimit,{'numeric'},{'real','scalar','finite','nonnegative'});
    if ~isempty(absoluteLimit)
        validateattributes(absoluteLimit,{'numeric'},{'real','scalar','finite','nonnegative'});
    end
    reference=double(reference);
    proposed=panel_scenarios(history,size(reference,2),bounds,delay,[],memory);
    assert(all(reference(:)>=bounds(1)) && all(reference(:)<=bounds(2)));
    scale=mean(abs(diff(double(history),1,2)),2);
    budget=scale*double(changeLimit);
    if ~isempty(absoluteLimit),budget=min(budget,double(absoluteLimit));end
    step=double(weight)*(proposed.path-reference);
    gap=bsxfun(@min,budget,bsxfun(@max,-budget,step));
    path=max(double(bounds(1)),min(double(bounds(2)),reference+gap));
    dx=abs(path-reference);
    assert(all(isfinite([scale;budget;step(:);path(:);dx(:);mean(dx,2)])));
    out=struct('status','SCENARIO','path',path,'reference',reference,'proposal',proposed.path, ...
        'steps',proposed.steps,'delay',proposed.delay,'weight',double(weight),...
        'change_limit',double(changeLimit),'absolute_limit',absoluteLimit,'memory',memory, ...
        'scale',scale,'budget',budget,'capped',bsxfun(@gt,abs(step),budget),...
        'point_bound',max(dx,[],2),'mae_penalty_bound',mean(dx,2),...
        'tail_penalty_bound',mean(dx(:,max(1,end-4):end),2),'terminal_penalty_bound',dx(:,end));
end
