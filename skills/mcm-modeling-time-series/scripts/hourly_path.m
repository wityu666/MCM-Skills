function r=hourly_path(y,budget,lower)
%HOURLY_PATH Predict 48 complete slots, given a released regular history.
% Validation and analogue positions are zero based. No future inputs.
    narginchk(1,3);
    if nargin<2, budget=1.5; end
    if nargin<3, lower=[]; end
    validateattributes(y,{'double'},{'real','finite','vector','nonempty'});
    validateattributes(budget,{'double'},{'real','finite','nonnegative','scalar'});
    if ~isempty(lower)
        validateattributes(lower,{'double'},{'real','finite','scalar'});
        assert(min(y)>=lower);
    end
    y=y(:); n=numel(y); assert(n>=24);
    steps=min(56,floor(n/24))*24;
    x=y(end-steps+1:end);
    ref=repmat(x(end-23:end),2,1);
    scale=0;
    if steps>24, scale=mean(abs(x(25:end)-x(1:end-24))); end
    cap=budget*scale; assert(isfinite(cap));
    k=min(12,max(0,floor((steps-336)/48)));
    r=struct('reference',ref,'origin',n-1,'folds',k,'history_start',n-steps, ...
        'starts',[],'analog_start',[],'losses',zeros(0,10),'scale',scale,'mae_penalty_limit',cap, ...
        'median_peak',[],'peak_forecast',[],'peak_correction',[]);
    r.menu={'day','week','week_median','week_blend','recent_change','phase_anomaly', ...
        'phase_return','analog_three','analog_five','phase_slope'};
    if k<4
        r.status='SHORT_HISTORY'; r.path=ref; r.raw=ref; r.shrink=0;
        r.weights=zeros(1,10); r.mae_penalty_bound=0;
        return
    end
    [values,offset]=options(x,lower);
    losses=zeros(k,10); residual=zeros(k,10); peak=zeros(k,1);
    starts=(n-48*k:48:n-48)';
    for j=1:k
        stop=starts(j)-(n-steps);
        v=options(x(1:stop),lower);
        z=x(stop+(1:48));
        losses(j,:)=mean(abs(v-z),1);
        peak(j)=max(z); residual(j,:)=peak(j)-max(v,[],1);
    end
    mult=max(losses,[],2);
    scaled=losses./max(mult,realmin);
    loss=mean(scaled./max(mean(scaled,2),realmin),1);
    if any(loss==0)
        w=double(loss==0);
    else
        w=(min(loss)./loss).^4;
    end
    w=w/sum(w);
    raw=values*w'; distance=mean(abs(raw-ref));
    frac=1;
    if distance>0, frac=min(1,cap/distance); end
    pred=ref+frac*(raw-ref);
    correction=median(residual,1)*w'; peakValue=max(values,[],1)*w'+correction;
    if ~isempty(lower), pred=max(lower,pred); peakValue=max(lower,peakValue); end
    assert(all(isfinite([pred;raw;peakValue;losses(:);w(:);correction])));
    r.path=pred; r.status='CANDIDATE'; r.raw=raw; r.shrink=frac; r.weights=w;
    r.mae_penalty_bound=mean(abs(pred-ref)); r.losses=losses;
    r.starts=starts; r.analog_start=n-offset(:);
    r.median_peak=median(peak); r.peak_forecast=peakValue; r.peak_correction=correction;
end

function [v,off]=options(y,lower)
    n=numel(y); days=n/24; h=(1:48)';
    blocks=reshape(y,24,days);
    current=blocks(:,end);
    d=repmat(current,2,1);
    wk=y(n+h-168*(1:min(4,floor(days/7))));
    w=wk(:,1); m=median(wk,2);
    ctr=repmat(median(blocks(:,end-13:end),2),2,1);
    delta=repmat(median(diff(blocks(:,end-4:end),1,2),2),2,1);
    offsets=2:days-1;
    gaps=current-blocks(:,end-offsets);
    % Scale before centering to preserve ties on exact integer data.
    ordered=cumsum(gaps,1);
    costs=cumsum(abs(24*gaps-ordered(end,:)),1);
    deviation=costs(end,:);
    assert(all(isfinite(deviation)));
    [~,rank]=sortrows([deviation(:) offsets(:)],[1 2]);
    chosen=rank(1:5); off=24*offsets(chosen);
    obs=y(n+h-off);
    adj=gaps(:,chosen); med=median(adj(end-5:end,:),1);
    short=median(obs(:,1:3)+mean(adj(end-5:end,1:3),1),2);
    f=exp(-h/7);
    long=median(obs+f*adj(end,:)+(1-f)*med,2);
    v=[d,w,m,.6*m+.4*w,d+(y(n)-y(n-24))*exp(-h/6), ...
        ctr+(y(n)-ctr(24))*exp(-h/12),ctr+(y(n)-ctr).*exp(-h/12), ...
        short,long,d+delta.*ceil(h/24)];
    if ~isempty(lower), v=max(lower,v); end
    assert(all(isfinite(v(:))));
end
