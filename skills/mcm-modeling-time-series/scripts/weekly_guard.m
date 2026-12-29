function r=weekly_guard(history,h,minimum,weeks,coverage,buffer)
%WEEKLY_GUARD Candidates: daily, weekly, median of same weekday and hour.
% Input uses NaN only for explicit gaps. Columns in folds are zero-based
% offset from the retained history start, then 3 validation losses.
    narginchk(1,6);
    if nargin<2,h=48;end
    if nargin<3,minimum=3;end
    if nargin<4,weeks=4;end
    if nargin<5,coverage=.95;end
    if nargin<6,buffer=0;end
    validateattributes(history,{'double'},{'vector','real','nonempty'});
    assert(~any(isinf(history)));
    validateattributes(h,{'double'},{'scalar','finite','real','integer','positive'});
    validateattributes(minimum,{'double'},{'scalar','real','finite','integer','>=',2});
    validateattributes(weeks,{'double'},{'scalar','real','finite','integer','positive'});
    validateattributes(coverage,{'double'},{'scalar','finite','real','positive','<=',1});
    validateattributes(buffer,{'double'},{'scalar','finite','real','nonnegative'});
    n=168*weeks;
    assert(numel(history)>=n);
    a=history(end-n+1:end);
    y=a(:);missing=sum(isnan(y));
    assert(missing<=(1-coverage)*n+1e-12);
    fc=paths(y,h);
    assert(all(isfinite(fc(:))),'Insufficient same-phase observations.');
    offsets=fliplr((n-h):-h:168);
    folds=NaN(numel(offsets),4);
    for i=1:numel(offsets)
        j=offsets(i);
        obs=y(j+1:j+h);
        if any(isnan(obs)), continue;end
        trial=paths(y(1:j),h);
        if any(isnan(trial(:))), continue;end
        loss=mean(abs(trial-obs),1);
        assert(all(isfinite(loss)),'Rescale observations.');
        folds(i,:)=[j loss];
    end
    skipped=offsets(isnan(folds(:,1)));
    folds=folds(~isnan(folds(:,1)),:);
    scores=NaN(1,3);
    if size(folds,1)>=2
        gains=sort(folds(:,2)-folds(:,2:4),1);
        scores=mean(gains(1:end-1,:),1);
        assert(all(isfinite(scores)),'Rescale gains.');
    end
    names={'daily','weekly','phase_median'};
    index=1;
    if size(folds,1)>=minimum && max(scores)>buffer
        [~,index]=max(scores);
    end
    r=struct('chosen',names{index},'history_start',numel(history)-n,'missing',missing,...
        'forecasts',fc,'selected',fc(:,index),'folds',folds,'excluded',skipped,...
        'min_without',scores,'enough_paths',size(folds,1)>=minimum);
end
function x=paths(y,h)
    n=numel(y);x=NaN(h,3);
    for j=1:h
        d=n-23+mod(j-1,24);
        w=n-167+mod(j-1,168);
        group=y(w:-168:1);group=group(~isnan(group));
        if isempty(group),continue;end
        a=y(d);
        if isnan(a)
            donors=y(d:-168:1);donors=donors(~isnan(donors));
            if isempty(donors),continue;end
            a=median(donors);
        end
        b=y(w);
        if isnan(b),b=median(group);end
        x(j,:)=[a b median(group)];
    end
end
