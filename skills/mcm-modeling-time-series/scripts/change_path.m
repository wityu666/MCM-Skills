function out=change_path(history,startWeekday,relativeBudget)
%CHANGE_PATH 48-hour nonnegative counts after a potential level change.
% Input calendar, clock and weekday conventions match commuter_path.
% The extra displacement limit is relative to that forecast, not to truth.
    narginchk(2,3);
    if nargin<3,relativeBudget=0.50;end
    validateattributes(relativeBudget,{'double'},{'real','scalar','finite','nonnegative'});
    base=commuter_path(history,startWeekday);
    past=reshape(history(end-671:end),168,4);
    ratios=NaN(7,1);counts=zeros(7,1);
    for day=1:7
        ix=(day-1)*24+(1:24);
        rows=past(ix,1:3);
        today=past(ix,4);
        both=isfinite(today) & sum(isfinite(rows),2)>=2;
        counts(day)=sum(both);
        if counts(day)<18,continue;end
        totals=0;
        for i=find(both)'
            good=rows(i,isfinite(rows(i,:)));
            totals=totals+median(good);
        end
        if totals>0
            ratios(day)=max(0.05,min(2.5,sum(today(both))/totals));
        end
    end
    n=sum(isfinite(ratios));
    if n<4
        status='LIMITED_SUPPORT';shift=1;
    else
        status='CANDIDATE';shift=median(ratios(isfinite(ratios)));
    end
    sustained=max(sum(ratios<=0.75),sum(ratios>=1.25))>=5;
    rate=0.5;
    if sustained,rate=0.8;end
    factor=max(1-relativeBudget,min(1+relativeBudget,1+rate*(shift-1)));
    path=base.path*factor;
    allowed=relativeBudget*mean(base.path);
    bound=mean(abs(path-base.path));
    assert(all(isfinite([path;allowed;bound])),'Rescale before calculating adjustments.');
    out=struct('status',status,'origin',base.origin,'start_weekday',startWeekday, ...
        'reference',base.reference,'base_path',base.path,'path',path,'matched_hours',counts, ...
        'ratios',ratios,'days_used',n,'sustained',sustained,'shift',shift,'factor',factor, ...
        'mae_penalty_bound',bound,'mae_penalty_limit',allowed);
end
