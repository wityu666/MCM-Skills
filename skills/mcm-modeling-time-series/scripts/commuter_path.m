function out=commuter_path(history,startWeekday,relativeBudget)
%COMMUTER_PATH Two-day forecast for counts on a declared weekly clock.
% First forecast slot is midnight. startWeekday is 0 Monday to 6 Sunday.
% Preserve explicit NaN gaps. Hours must be aligned before calling.
    narginchk(2,3);
    if nargin<3,relativeBudget=0.15;end
    validateattributes(history,{'double'},{'real','vector','nonempty'});
    validateattributes(startWeekday,{'double'},{'real','scalar','finite','integer','>=',0,'<=',6});
    validateattributes(relativeBudget,{'double'},{'real','scalar','finite','nonnegative'});
    n=numel(history);
    assert(n>=672 && all(isnan(history(:)) | (isfinite(history(:)) & history(:)>=0)), ...
        'Use at least 672 nonnegative reporting slots with NaN for missing.');
    x=history(end-671:end);
    clock=reshape(x,24,28);
    missing=sum(isnan(x));
    assert(missing<=33,'Too many unavailable reporting slots.');
    weekend=mod(startWeekday+(0:27),7)>=5;
    ref=zeros(48,1);
    dayType=ref;
    weekMean=ref;
    support=ref;
    kindSupport=ref;
    for h=0:47
        same=x(1+h:168:672);
        same=same(~isnan(same));
        assert(~isempty(same),'No matching weekday observation.');
        isWeekend=mod(startWeekday+floor(h/24),7)>=5;
        broad=clock(1+mod(h,24),weekend==isWeekend);
        broad=broad(~isnan(broad));
        ref(h+1)=median(same);
        weekMean(h+1)=mean(same);
        dayType(h+1)=median(broad);
        support(h+1)=numel(same);
        kindSupport(h+1)=numel(broad);
    end
    days=clock(:,7:7:28);
    common=all(~isnan(days),2);
    factor=1;
    if sum(common)>=18
        levels=mean(days(common,:),1);
        anchor=median(levels(1:3));
        if anchor>0
            factor=1+0.15*(min(1.75,max(0.45,levels(4)/anchor))-1);
        end
    end
    raw=factor*(0.5*ref+0.25*weekMean+0.25*dayType);
    distance=mean(abs(raw-ref));
    limit=relativeBudget*mean(ref);
    assert(all(isfinite([raw; ref; dayType; weekMean; distance; limit])), ...
        'Rescale observations and limits.');
    shrink=1;
    if distance>0,shrink=min(1,limit/distance);end
    path=ref+shrink*(raw-ref);
    out=struct('status','CANDIDATE','origin',n-1,'history_start',n-672,...
        'start_weekday',startWeekday,'missing',missing,'support',support,...
        'kind_support',kindSupport,'matched',sum(common),'adjustment',factor,...
        'reference',ref,'weekday_mean',weekMean,'day_type',dayType,'path',path,...
        'raw',raw,'shrink',shrink,'mae_penalty_limit',limit,...
        'mae_penalty_bound',mean(abs(path-ref)));
end
