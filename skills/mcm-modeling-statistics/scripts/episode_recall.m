function out=episode_recall(times,scores,events,last,horizon,cutoff,cooldown,budget)
%EVENT_ALERTS Complete one-episode scoring. End is terminal, not censoring.
% At t predict the first event in (t,min(t+horizon,last)]. One credit per event.
    narginchk(8,8);
    x={last,horizon,cutoff,cooldown,budget};
    for i=1:numel(x)
        if ~vec(x{i}) || ~isscalar(x{i})
            error('episode_recall:parameter','Finite real scalars required.');
        end
    end
    if ~vec(times) || ~vec(scores) || ~vec(events)
        error('episode_recall:vector','Invalid vectors.');
    end
    t=double(times(:)); p=double(scores(:)); y=double(events(:));
    last=double(last); horizon=double(horizon); cutoff=double(cutoff);
    cooldown=double(cooldown); budget=double(budget);
    v=[last;horizon;cooldown;budget;t;y];
    if any(v<0 | v>=2^50 | v~=floor(v)) || any(diff(t)<=0) || any(diff(y)<=0) || ...
            any(t>=last) || any(y>last) || horizon<1 || cooldown<1 || ...
            numel(t)~=numel(p) || any([p;cutoff]<0 | [p;cutoff]>1)
        error('episode_recall:clock','Invalid ticks, probabilities or budget.');
    end
    issue=false(size(t)); ready=0; a=0;
    for i=1:numel(t)
        if a==budget, break; end
        if t(i)>=ready && p(i)>=cutoff
            issue(i)=true; ready=t(i)+cooldown; a=a+1;
        end
    end
    n=numel(y); covered=false(n,1); hit=false(n,1); j=1; h=0; pairs=zeros(a,2);
    for i=1:numel(t)
        while j<=n && y(j)<=t(i), j=j+1; end
        if j<=n && y(j)<=t(i)+horizon
            covered(j)=true;
            if issue(i) && ~hit(j)
                hit(j)=true; h=h+1; pairs(h,:)=[t(i) y(j)];
            end
        end
    end
    e=sum(covered);
    out=struct('alerts',a,'hits',h,'false_alarms',a-h,'events',n,'eligible',e,...
        'precision',ratio(h,a),'recall',ratio(h,n),'conditional_recall',ratio(h,e),...
        'f1',ratio(2*h,a+n),'conditional_f1',ratio(2*h,a+e),'issued',t(issue),'matched',pairs(1:h,:));
end

function ok=vec(x)
    ok=isnumeric(x) && isreal(x) && (isvector(x) || isempty(x)) && all(isfinite(x(:)));
end
function r=ratio(a,b)
    r=NaN;
    if b>0, r=a/b; end
end
