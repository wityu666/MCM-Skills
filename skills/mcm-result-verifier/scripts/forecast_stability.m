function out = forecast_stability(data,lockedAt,weights,minimum,tolerance,worstAllowed,reused,expectedKeys,requireUnitRobustness,requireWindowRobustness)
%FORECAST_STABILITY Matched MAE, deletion diagnostics and guarded selection.
% Numeric columns: series ID, origin, known by, target, truth released,
% role (0 validation, 1 test), observation, reference, alternative.
% Each horizon is treated separately. Supply fixed weights before testing.
% NaN metrics denote absence of a denominator, not a zero score.
% Optionally require positive validation gain after deletion of any one
% unit, using unit-equal means. Include the expected keys with this option.
% Tenth argument also removes each overlapping validation cluster.
    narginchk(2,10);
    if nargin<10,requireWindowRobustness=false;end
    assert(islogical(requireWindowRobustness) && isscalar(requireWindowRobustness));
    if nargin<9,requireUnitRobustness=false;end
    assert(islogical(requireUnitRobustness) && isscalar(requireUnitRobustness));
    if nargin<3, weights=[0 .25 .5 .75 1]; end
    if nargin<4, minimum=3; end
    if nargin<5, tolerance=0; end
    if nargin<6, worstAllowed=[]; end
    if nargin<7, reused=false; end
    assert(isa(data,'double') && isreal(data) && ismatrix(data) && ...
        size(data,2)==9 && all(isfinite(data(:))), 'Finite n-by-9 double matrix required.');
    ints=data(:,1:6);
    assert(all(abs(ints(:))<flintmax & ints(:)==fix(ints(:))) && ...
           all(ismember(ints(:,6),[0 1])) && all(ints(:,1)>0),'Require exact integer IDs, times and roles.');
    validateattributes(lockedAt,{'double'},{'scalar','real','integer','finite','>',-flintmax,'<',flintmax});
    validateattributes(weights,{'double'},{'vector','real','finite','nonnegative','<=',1});
    validateattributes(minimum,{'double'},{'scalar','real','finite','integer','>=',2,'<',flintmax});
    validateattributes(tolerance,{'double'},{'scalar','real','finite','nonnegative'});
    if ~isempty(worstAllowed)
        validateattributes(worstAllowed,{'double'},{'scalar','real','finite','nonnegative'});
    end
    assert(islogical(reused) && isscalar(reused),'Explicit reuse flag required.');
    w=sort(weights(:));
    assert(numel(unique(w))==numel(w) && w(1)==0 && w(end)==1,'Distinct weights with endpoints required.');
    assert(all(data(:,3)<=data(:,2) & data(:,2)<data(:,4) & data(:,4)<=data(:,5)), ...
        'Invalid time order.');
    h=data(:,4)-data(:,2);
    assert(all(h<flintmax),'Horizon outside exact integer range.');
    target=data(:,6)==1;
    assert(all(data(target,2)>=lockedAt) && all(data(~target,5)<=lockedAt),'Invalid split.');
    assert(size(unique(data(:,[1 2 4]),'rows'),1)==size(data,1),'Duplicate forecast row.');
    if nargin>=8
        assert(isa(expectedKeys,'double') && isreal(expectedKeys) && size(expectedKeys,2)==3 ...
           && isequal(sortrows(expectedKeys),sortrows(data(:,[1 2 4]))),'Declared panel and observations disagree.');
    end
    sorted=sortrows(data,[1 4]);
    agreement=all(diff(sorted(:,[1 4]))==0,2);
    if size(sorted,1)>1
        assert(~any(agreement & any(diff(sorted(:,[5 7]))~=0,2)),'Evaluation vintage conflict.');
    end
    if ~any(target)
        status='NO_TEST_ROWS';
    elseif reused
        status='DESCRIPTIVE_ONLY';
    else
        status='LOCKED_COMPARISON';
    end
    hs=unique(h);
    out=struct('status',status,'horizons',hs,'by_horizon',{{}},'expected_grid_checked',nargin>=8,...
        'require_unit_robustness',requireUnitRobustness, ...
        'require_window_robustness',requireWindowRobustness);
    for j=1:numel(hs)
        train=data(h==hs(j)&~target,:);
        hold=data(h==hs(j)&target,:);
        value=0; selected=0;
        cv=cell(numel(w),1);
        for i=1:numel(w)
            summary=score(train,w(i),tolerance);
            cv{i}=summary;
            if isempty(summary) || w(i)==0, continue; end
            if summary.nonoverlap_chain>=minimum && summary.origin_gain>tolerance && ...
                    summary.row_gain>tolerance && summary.unit_gain>tolerance && ...
                    (isempty(worstAllowed) || summary.worst_origin_gain>=-worstAllowed) && ...
                    (~requireUnitRobustness || summary.min_without_unit>tolerance) && ...
                    (~requireWindowRobustness || summary.min_without_window>tolerance) && ...
                    summary.min_without>max(tolerance,value)
                value=summary.min_without; selected=w(i);
            end
        end
        ref=sortrows(hold,[2 1]);
        y=(1-selected)*ref(:,8)+selected*ref(:,9);
        chosen=score(hold,selected,tolerance);full=score(hold,1,tolerance);
        cost=NaN;
        if ~isempty(chosen),cost=chosen.candidate_mae-full.candidate_mae;end
        out.by_horizon{j}=struct('horizon',hs(j),'weight',selected,'weights',w,'validation',{cv}, ...
            'test_selected',chosen,'test_full_candidate',full,'selected_minus_candidate_mae',cost,...
            'validation_support',evidence(cv{end},minimum,tolerance),...
            'selected_test_support',evidence(chosen,minimum,tolerance),...
            'full_candidate_test_support',evidence(full,minimum,tolerance),...
            'predictions',[ref(:,[1 2 4]) y]);
    end
end

function code=evidence(q,n,tol)
    if isempty(q),code='NO_SCORE';
    elseif q.nonoverlap_chain<n,code='LIMITED_SUPPORT';
    elseif q.origin_gain<=tol,code='NO_MEAN_GAIN';
    elseif min(q.unit_gain,q.row_gain)<=tol,code='WEIGHTING_SENSITIVE';
    elseif ~(q.min_without>tol),code='OMISSION_UNSTABLE';
    elseif q.members_worse>0,code='SOME_UNITS_WORSE';
    else,code='DESCRIPTIVE_GAIN';
    end
end

function r=score(a,w,tol)
    if isempty(a), r=[];return;end
    pred=(1-w)*a(:,8)+w*a(:,9);
    base=abs(a(:,7)-a(:,8));err=abs(a(:,7)-pred);
    gap=base-err;
    [times,~,k]=unique(a(:,2));
    [ids,~,u]=unique(a(:,1));
    avg=accumarray(k,gap,[],@mean);
    m=accumarray(u,gap,[],@mean);
    [loss,i]=min(m);
    leaveUnit=NaN;
    critical=NaN;
    unitSensitive=NaN;
    if numel(ids)>1
        [~,best]=max(m);
        critical=ids(best);
        leaveUnit=mean(m((1:numel(m))~=best));
        assert(isfinite(leaveUnit),'Rescale the gains.');
        unitSensitive=leaveUnit<=tol;
    end
    n=numel(times);
    totals=accumarray(k,1);
    if n>1
        loo=(sum(avg)-avg)/(n-1);
        [~,largest]=max(abs(avg));
        loo(largest)=mean(avg((1:n)~=largest));
        worst=min(loo);
    else
        loo=NaN;worst=NaN;
    end
    step=a(1,4)-a(1,2); count=0;previous=-Inf;
    for t=times'
        if t>=previous+step, count=count+1;previous=t;end
    end
    b=accumarray(k,base,[],@mean);v=accumarray(k,err,[],@mean);
    [~,ix]=min(avg);
    assert(all(isfinite([b;v;m;avg;mean(avg);mean(gap);mean(m)])) && ...
           (n==1 || all(isfinite(loo))),'Rescale before calculating losses.');
    [before,preErr]=accumulate(avg);
    [back,backErr]=accumulate(flipud(avg));
    after=flipud(back); postErr=flipud(backErr);
    l=1;last=0;low=Inf;centre=NaN;removed=0;
    for j=1:n
        while l<j && times(j)-times(l)>=step,l=l+1;end
        while last<n && times(last+1)-times(j)<step,last=last+1;end
        taken=last-l+1;removed=max(removed,taken);
        if taken==n
            low=NaN;centre=NaN;break
        end
        retained=((before(l)+after(last+1))+(preErr(l)+postErr(last+1)))/(n-taken);
        assert(isfinite(retained),'Rescale before window diagnostics.');
        if retained<low,low=retained;centre=times(j);end
    end
    r=struct('min_without_window',low,'critical_window',centre,'max_origins_removed',removed, ...
        'n',size(a,1),'origins',n,'units',numel(ids),'origin_gain',mean(avg), ...
        'row_gain',mean(gap),'unit_gain',mean(m),'min_without',worst,'worst_unit',ids(i), ...
        'worst_unit_gain',loss,'worst_origin_gain',min(avg),'positive',sum(avg>tol), ...
        'critical_unit',critical,'min_without_unit',leaveUnit,'unit_omission_sensitive',unitSensitive, ...
        'worst_origin',times(ix),'worst_target',times(ix)+step,'by_unit',[ids accumarray(u,1) m],...
        'members_improved',sum(m>tol),'members_worse',sum(m< -tol),'members_tied',sum(abs(m)<=tol),...
        'negative',sum(avg< -tol),'tied',sum(abs(avg)<=tol),'baseline_mae',mean(b), ...
        'candidate_mae',mean(v),'overlapping',any(diff(times)<step),'nonoverlap_chain',count, ...
        'by_origin',[times totals b v avg loo]);
end

function [s,c]=accumulate(x)
    % Prefix sums with Neumaier compensation for unbalanced signed gains.
    s=zeros(numel(x)+1,1);c=s;
    for k=1:numel(x)
        s(k+1)=s(k)+x(k);
        if abs(s(k))>=abs(x(k))
            residual=(s(k)-s(k+1))+x(k);
        else
            residual=(x(k)-s(k+1))+s(k);
        end
        c(k+1)=c(k)+residual;
    end
    assert(all(isfinite(s)) && all(isfinite(c)),'Rescale before summing gains.');
end
