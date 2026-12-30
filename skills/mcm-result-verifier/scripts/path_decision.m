function out=path_decision(clock,actual,baseline,candidate,h,lockedAt,minimum,panel,tol,expected)
%PATH_DECISION Compare complete validation paths only. No test labels.
% clock columns are numeric unit, region, origin, feature availability and
% final truth release. Other matrices have one row per clock row, h columns.
% Optional expected is a two-column roster of unit and origin pairs.
    narginchk(6,10);
    if nargin<7, minimum=3; end
    if nargin<8, panel=true; end
    if nargin<9, tol=0; end
    validateattributes(h,{'double'},{'integer','positive','finite','real','scalar','<',flintmax});
    validateattributes(lockedAt,{'double'},{'integer','finite','real','scalar'});
    validateattributes(minimum,{'double'},{'integer','finite','real','scalar','>=',3});
    validateattributes(tol,{'double'},{'nonnegative','finite','real','scalar'});
    assert(abs(lockedAt)<flintmax && minimum<flintmax && islogical(panel) && isscalar(panel));
    validateattributes(clock,{'double'},{'integer','real','finite','2d','ncols',5});
    n=size(clock,1);
    assert(all(abs(clock(:))<flintmax));
    for a={actual,baseline,candidate}
        validateattributes(a{1},{'double'},{'real','finite','size',[n,h]});
    end
    uid=clock(:,1); group=clock(:,2); origin=clock(:,3);
    known=clock(:,4); release=clock(:,5);
    assert(all(known<=origin & origin+h<=release & release<=lockedAt));
    assert(all(abs(origin+h)<flintmax));
    keys=sortrows([uid,origin]); units=unique(uid);
    assert(size(unique(keys,'rows'),1)==n && (panel || numel(units)<=1));
    if nargin==10
        validateattributes(expected,{'double'},{'integer','real','finite','size',[n,2]});
        assert(isequal(sortrows(expected),keys));
    end
    for id=units'
        mask=(uid==id);
        assert(isscalar(unique(group(mask))));
        periods=bsxfun(@plus,origin(mask),1:h);
        labels=actual(mask,:);
        [vals,order]=sort(periods(:)); sorted=labels(order);
        assert(all(diff(vals)~=0 | sorted(2:end)==sorted(1:end-1)));
    end
    times=unique(origin); spaced=zeros(numel(times),1); count=0;
    for t=times'
        if count==0 || t-spaced(count)>=h
            count=count+1; spaced(count)=t;
        end
    end
    disjoint=spaced(1:count);
    out=struct('choice','BASELINE','reasons',{{}},'n',n,'origins',numel(times),'disjoint',disjoint, ...
        'units',numel(units),'horizon',h,'locked_at',lockedAt,'panel',panel, ...
        'minimum',minimum,'tolerance',tol,'results',struct());
    if count<minimum,out.reasons{end+1}='INSUFFICIENT_DISJOINT_ORIGINS'; end
    ab=abs(baseline-actual); ac=abs(candidate-actual);
    assert(all(isfinite(ab(:))) && all(isfinite(ac(:))));
    labels={'path','last_block','endpoint'};
    fields={'gain','row_gain','unit_gain','min_without_window'};
    if panel,fields=[fields,{'min_delete_unit','min_delete_region'}];end
    slices={1:h,max(1,h-4):h,h};
    for k=1:3
        name=labels{k};
        if n==0
            out.results.(name)=[];
            continue
        end
        b=mean(ab(:,slices{k}),2); c=mean(ac(:,slices{k}),2);
        dg=b-c;
        [~,~,idx]=unique(origin); [~,~,iu]=unique(uid);
        by=accumarray(idx,dg,[],@mean);
        score=struct('baseline',mean(accumarray(idx,b,[],@mean)), ...
            'candidate',mean(accumarray(idx,c,[],@mean)),'gain',mean(by), ...
            'row_gain',mean(dg),'unit_gain',mean(accumarray(iu,dg,[],@mean)), ...
            'min_without_window',NaN,'critical_window',NaN,'max_origins_removed',0);
        [score.min_delete_unit,score.critical_unit]=drop_min(dg,idx,uid);
        [score.min_delete_region,score.critical_region]=drop_min(dg,idx,group);
        gains=NaN(size(times)); removed=zeros(size(times));
        for j=1:numel(times)
            ok=(abs(times-times(j))>=h);
            removed(j)=sum(~ok);
            if any(ok), gains(j)=mean(by(ok)); end
        end
        score.worst_origin=min(by);
        score.max_origins_removed=max(removed);
        if all(isfinite(gains))
            [score.min_without_window,index]=min(gains);
            score.critical_window=times(index);
        end
        out.results.(name)=score;
        for j=1:numel(fields)
            x=score.(fields{j});
            if ~isfinite(x) || x<=tol, out.reasons{end+1}=[name '.' fields{j}]; end
        end
    end
    if isempty(out.reasons),out.choice='CANDIDATE';end
end

function [g,id]=drop_min(d,idx,unit)
    g=NaN; id=NaN;
    parties=unique(unit); z=NaN(size(parties));
    for i=1:numel(parties)
        keep=unit~=parties(i);
        if numel(unique(idx(keep)))<max(idx),return;end
        z(i)=mean(accumarray(idx(keep),d(keep),[],@mean));
    end
    [g,ix]=min(z); id=parties(ix);
end
