function out = guard_path(history,period,horizon,windows,minimum,buffer,delay)
%GUARD_PATH Diagnose complete, spaced paths at a fixed release delay.
% Input is only the regular already published prefix. Indices are zero-based.
% Columns in folds: last known, issue date, first and last targets, baseline
% MAE and gain at weights 0, .25, .50, .75, 1. NaN = no deletion statistic.
    narginchk(3,7);
    if nargin<4, windows=8; end
    if nargin<5, minimum=3; end
    if nargin<6, buffer=0; end
    if nargin<7, delay=0; end
    validateattributes(history,{'double'},{'vector','finite','real','nonempty'});
    validateattributes(period,{'double'},{'scalar','finite','integer','positive','real'});
    validateattributes(horizon,{'double'},{'scalar','finite','integer','positive','real'});
    validateattributes(windows,{'double'},{'scalar','finite','integer','positive','real'});
    validateattributes(minimum,{'double'},{'scalar','finite','integer','>=',2,'real'});
    validateattributes(buffer,{'double'},{'scalar','finite','nonnegative','real'});
    validateattributes(delay,{'double'},{'scalar','finite','integer','nonnegative','real'});
    y=history(:);
    n=numel(y);
    assert(n>=2*period,'Two complete cycles required.');
    grid=0:.25:1;
    count=min(windows,max(0,floor((n-delay-max(6,2*period))/horizon)));
    folds=zeros(count,5+numel(grid));
    for i=1:count
        finish=n-(count-i+1)*horizon-delay;
        [s,~,p]=paths(y(1:finish),period,horizon,delay);
        ideal=y(finish+delay+(1:horizon));
        ideal=ideal(:);
        ref=mean(abs(ideal-s));
        values=mean(abs(ideal-(s*(1-grid)+p*grid)),1);
        folds(i,:)=[finish-1 finish+delay-1 finish+delay finish+delay+horizon-1 ref ref-values];
    end
    assert(all(isfinite(folds(:))),'Rescale before comparing paths.');
    scores=NaN(size(grid));
    if count>=2
        gains=sort(folds(:,6:end),1);
        scores=mean(gains(1:end-1,:),1);
        assert(all(isfinite(scores)),'Rescale before deleting a fold.');
    end
    w=0;
    if count<minimum
        status='INSUFFICIENT_PATHS';
    elseif max(scores)>buffer
        [~,idx]=max(scores);
        w=grid(idx);
        status='MIXTURE';
    else
        status='KEEP_SEASONAL';
    end
    [s,d,p]=paths(y,period,horizon,delay);
    chosen=(1-w)*s+w*p;
    assert(all(isfinite(chosen)),'Rescale outputs.');
    out=struct('weight',w,'origin',n+delay-1,'last_known',n-1,'horizon',horizon,...
        'period',period,'delay',delay,'minimum',minimum,'buffer',buffer,'folds',folds,...
        'candidates',[grid(:) scores(:)],'status',status,'path',chosen,'pool',p,...
        'last',repmat(y(end),horizon,1),'seasonal',s,'damped',d);
end

function [s,d,p]=paths(y,m,h,g)
    k=min(3,floor(numel(y)/m));
    tail=reshape(y(end-k*m+1:end),m,k);
    season=mean(tail,2)-mean(tail(:));
    level=mean(tail(:,end));
    delta=y(m+1:end)-y(1:end-m);
    slope=median(delta(max(1,end-max(7,3*m)+1):end))/m;
    phi=.8^(1/m);
    step=(1:h+g)';
    distance=(m-1)/2+cumsum(phi.^step);
    phase=mod(step(g+1:end)-1,m)+1;
    v=tail(:,end);
    s=v(phase);
    d=level+season(phase)+slope*distance(g+1:end);
    p=.25*y(end)+.25*s+.5*d;
    assert(all(isfinite([s;d;p])),'Rescale before forecasting.');
end
