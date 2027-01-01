function out=panel_trend(history,reference,bounds,delay,changeLimit)
%PANEL_TREND Conditional path, no selection or adoption.
% Rows are comparable, aligned annual series. A released n-by-m panel
% ends delay periods before issue. Reference column 1 targets delay+1.
% Inputs contain no outcomes. Preserve identities and actual clocks upstream.
% One fraction per row controls maximum excess loss in observation units.
    narginchk(3,5);
    if nargin<4,delay=0;end
    if nargin<5,changeLimit=8;end
    validateattributes(history,{'numeric'},{'nonempty','real','finite','2d'});
    [n,m]=size(history);
    assert(n>=2 && m>=12 && m<=256);
    validateattributes(reference,{'numeric'},{'nonempty','real','finite','2d','nrows',n});
    validateattributes(bounds,{'numeric'},{'real','finite','numel',2,'vector'});
    validateattributes(delay,{'numeric'},{'real','finite','integer','scalar','nonnegative'});
    validateattributes(changeLimit,{'numeric'},{'real','finite','scalar','nonnegative','<=',100});
    delay=double(delay); changeLimit=double(changeLimit);
    x=double(history); reference=double(reference);
    h=size(reference,2); assert(delay+h<2^52);
    t=delay+(1:h); lo=double(bounds(1));hi=double(bounds(2));
    assert(lo<hi && isfinite(hi-lo));
    assert(all(x(:)>=lo & x(:)<=hi) && all(reference(:)>=lo & reference(:)<=hi));
    base=min(x(:)); span=max(x(:))-base;
    if span==0,span=1;end
    y=(x-base)/span; k=floor(m/3);
    a=median(y(:,1:k),2);
    b=median(y(:,k+1:m-k),2);
    c=median(y(:,m-k+1:end),2);
    direction=@(v) sign(v).*(abs(v)>64*eps);
    agreement=abs(mean(direction(c-a)));
    sustained=mean(direction(b-a).*direction(c-b)>0);
    rowmean=mean(y,2);
    across=median(abs(rowmean-median(rowmean)));
    within=median(mean(abs(bsxfun(@minus,y,rowmean)),2));
    separation=0;
    if across+within>0,separation=across/(across+within);end
    clamp=@(v) min(1,max(0,v));
    support=clamp((agreement-.32)/.52)*clamp((sustained-.38)/.43)* ...
        clamp((n-3)/12)*clamp((separation-.10)/.55);
    movement=sum(abs(diff(y,1,2)),2);
    den=movement;den(den==0)=1;
    net=abs(y(:,end)-y(:,1))./den;
    level=clamp((.88-sustained)/.5)*clamp((.88-median(net))/.5);
    active=clamp(mean(diff(x,1,2)~=0,2)/.65);
    trend=active*support;
    revert=(1-trend)*level;
    centered=(0:m-1)-(m-1)/2;
    slope=(bsxfun(@minus,y,rowmean)*centered')/(centered*centered')*span;
    line=min(hi,max(lo,bsxfun(@plus,x(:,end),slope*t)));
    avg=min(hi,max(lo,base+span*rowmean));
    constant=all(bsxfun(@eq,x,x(:,end)),2);
    avg(constant)=x(constant,end);
    change=.45*bsxfun(@times,trend,line-reference)+ ...
        .35*bsxfun(@times,revert,bsxfun(@minus,avg,reference));
    proposal=min(hi,max(lo,reference+bsxfun(@times,clamp(t/18),change)));
    scale=mean(abs(diff(x,1,2)),2);
    budget=scale*changeLimit;
    peak=max(abs(proposal-reference),[],2);
    part=ones(n,1); idx=(peak>budget);
    part(idx)=budget(idx)./peak(idx);
    part(budget==0)=0;
    path=min(hi,max(lo,reference+bsxfun(@times,part,proposal-reference)));
    for i=find(any(bsxfun(@gt,abs(path-reference),budget),2))'
        under=0;over=part(i);
        best=reference(i,:);
        for iter=1:64
            trial=under+(over-under)*.5;
            if trial==under || trial==over,break;end
            v=min(hi,max(lo,reference(i,:)+trial*(proposal(i,:)-reference(i,:))));
            if max(abs(v-reference(i,:)))<=budget(i)
                under=trial;best=v;
            else
                over=trial;
            end
        end
        part(i)=under;path(i,:)=best;
    end
    gap=abs(path-reference);
    assert(all(isfinite([gap(:);scale;budget;path(:);slope;proposal(:)])));
    assert(all(max(gap,[],2)<=budget));
    out=struct('status','SCENARIO','path',path,'reference',reference, ...
        'proposal',proposal,'steps',t,'delay',delay,'slope',slope, ...
        'agreement',agreement,'sustained',sustained,'separation',separation, ...
        'line_support',trend,'level_support',revert,'change_limit',changeLimit, ...
        'fraction',part,'scale',scale,'budget',budget,'point_bound',max(gap,[],2), ...
        'mae_penalty_bound',mean(gap,2),'tail_penalty_bound',mean(gap(:,max(1,end-4):end),2), ...
        'terminal_penalty_bound',gap(:,end));
end
