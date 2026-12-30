function out=previous_windows(previous,proposed,historyComplete)
%PREVIOUS_WINDOWS Check overlap with older scored targets, not within a fold.
% Columns: source family ID, raw SHA-256 dictionary ID, entity ID,
% target ID, common clock ID, inclusive first tick, exclusive end tick.
% The same verified codebook must be used in both matrices.
% Status codes 1..6: EXACT, FULLY_COVERED, PARTIAL, OTHER_DATES,
% OTHER_SERIES, UNLISTED_SOURCE. Missing denominator is NaN.
    narginchk(2,3);
    if nargin<3,historyComplete=false;end
    assert(islogical(historyComplete)&&isscalar(historyComplete));
    validate_table(previous);validate_table(proposed);
    combined=[previous;proposed];
    if ~isempty(combined)
        [~,~,id]=unique(combined(:,2));
        assert(isequal(accumarray(id,combined(:,1),[],@min),accumarray(id,combined(:,1),[],@max)), ...
            'Resolve multiple names for one source digest.');
        [~,~,key]=unique(combined(:,[1 3 4]),'rows');
        assert(isequal(accumarray(key,combined(:,5),[],@min),accumarray(key,combined(:,5),[],@max)), ...
            'Reconcile calendar, unit, epoch and time zone.');
    end
    n=size(proposed,1); m=size(previous,1);
    counts=zeros(n,1); code=zeros(n,1);seen=false(n,1);bytes=seen;series=seen;
    for j=1:n
        item=proposed(j,:);
        seen(j)=any(previous(:,1)==item(1));
        bytes(j)=any(previous(:,2)==item(2));
        mask=previous(:,1)==item(1) & previous(:,3)==item(3) & previous(:,4)==item(4);
        series(j)=any(mask);
        a=item(6);b=item(7);
        if ~series(j)
            code(j)=6-double(seen(j));
            continue
        end
        old=sortrows(previous(mask,[6 7]),[1 2]);
        pos=a;
        for i=1:size(old,1)
            if old(i,1)>=b,break;end
            left=max(pos,old(i,1));right=min(b,old(i,2));
            if right>left
                counts(j)=counts(j)+(right-left);
                pos=right;
            end
            if pos==b,break;end
        end
        if any(old(:,1)==a & old(:,2)==b)
            code(j)=1;
        elseif counts(j)==b-a
            code(j)=2;
        elseif counts(j)>0
            code(j)=3;
        else
            code(j)=4;
        end
    end
    if n==0
        status='NO_WINDOWS'; fraction=NaN;
    elseif historyComplete
        status='LEDGER_COMPARED';fraction=sum(counts>0)/n;
    else
        status='HISTORY_UNVERIFIED';fraction=sum(counts>0)/n;
    end
    out=struct('status',status,'prior_windows',m,'windows',n,'history_complete',historyComplete, ...
        'same_source',sum(seen),'same_bytes',sum(bytes),'exact',sum(code==1), ...
        'shared',sum(counts>0),'no_shared_target',sum(counts==0),'shared_fraction',fraction, ...
        'status_code',code,'shared_ticks',counts,'uncovered_ticks',proposed(:,7)-proposed(:,6)-counts, ...
        'source_seen',seen,'bytes_seen',bytes,'series_seen',series);
end

function validate_table(a)
    assert(isa(a,'double') && isreal(a) && ismatrix(a) && size(a,2)==7 && ...
        all(isfinite(a(:))) && all(abs(a(:))<flintmax) && all(a(:)==fix(a(:))), ...
        'Use seven finite exact integer columns.');
    assert(all(all(a(:,1:5)>0)) && all(a(:,7)>a(:,6)) && all(a(:,7)-a(:,6)<flintmax), ...
        'Positive codebook entries and a nonempty half-open interval are required.');
    assert(size(unique(a,'rows'),1)==size(a,1),'Collapse repeated runs within one ledger.');
end
