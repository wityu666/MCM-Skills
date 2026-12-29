function out=path_audit(plan,rows,horizon,stride,tolerance)
%PATH_AUDIT Loss comparison after both forecasts were fixed.
% Plan [unit origin block]. Rows [unit origin status baseline candidate].
% status 0=unissued, 1=outcome incomplete, 2=scored. Missing losses use NaN.
% Positive gain means a lower candidate loss. Integer time, common ticks.
    narginchk(3,5);
    if nargin<4,stride=1;end
    if nargin<5,tolerance=0;end
    validateattributes(plan,{'double'},{'nonempty','real','integer','finite','2d','ncols',3});
    validateattributes(rows,{'double'},{'nonempty','real','2d','ncols',5});
    validateattributes(horizon,{'double'},{'real','finite','scalar','positive','integer','<',flintmax});
    validateattributes(stride,{'double'},{'real','finite','scalar','positive','integer','<',flintmax});
    validateattributes(tolerance,{'double'},{'real','finite','scalar','nonnegative'});
    assert(all(abs(plan(:))<flintmax) && all(plan(:,1)>0) && all(plan(:,3)>0));
    plan=sortrows(plan,[1 2]);rows=sortrows(rows,[1 2]);
    assert(isequal(plan(:,1:2),rows(:,1:2)) && size(unique(plan(:,1:2),'rows'),1)==size(rows,1));
    [~,~,idx]=unique(plan(:,2));
    assert(all(accumarray(idx,plan(:,3),[],@min)==accumarray(idx,plan(:,3),[],@max)));
    times=plan(:,2)-min(plan(:,2));
    assert(all(times<flintmax) && all(mod(times,stride)==0));
    assert(all(ismember(rows(:,3),[0 1 2])));
    ok=rows(:,3)==2;
    actual=rows(ok,4:5);missing=rows(~ok,4:5);
    assert(all(isfinite(actual(:))) && all(actual(:)>=0) && all(isnan(missing(:))));
    unit=unique(plan(:,1));block=unique(plan(:,3));
    k=ceil(horizon/stride);phase=mod(times/stride,k);
    x=[plan(ok,:) actual(:,1)-actual(:,2) phase(ok)];
    [gain,rgain,~,m]=estimate(x,unit);
    n=numel(unit);
    covered=zeros(n,7);byUnit=zeros(0,5);
    for i=1:n
        mask=rows(:,1)==unit(i);st=rows(mask,3);
        covered(i,:)=[unit(i) nnz(mask) nnz(st>0) nnz(st==2) nnz(st==0) nnz(st==1) m(i)];
    end
    if n>1,byUnit=leave_out(x,unit,unit,1);end
    byBlock=zeros(0,5);
    if numel(block)>1,byBlock=leave_out(x,block,unit,3);end
    offsets=unique(x(:,5));subsets=zeros(numel(offsets),5);
    for i=1:numel(offsets)
        w=x(x(:,5)==offsets(i),:);
        [g,r,count]=estimate(w,unit);
        subsets(i,:)=[offsets(i) size(w,1) count g r];
    end
    lost=setdiff(block,unique(x(:,3)));
    u=min_valid(byUnit,n-1);b=min_valid(byBlock,n);o=min_valid(subsets,n);
    if ~isempty(lost),b=NaN;end
    if numel(offsets)~=k,o=NaN;end
    weak=unit(m< -tolerance);
    if isempty(x),status='NO_SCORE';
    elseif any(isnan(m)) || any(isnan([u b o])),status='INCOMPLETE_SUPPORT';
    elseif min(gain,rgain)<=tolerance,status='NO_SHARED_MEAN_GAIN';
    elseif min([u b o])<=tolerance,status='SENSITIVE';
    elseif ~isempty(weak),status='SOME_UNITS_WORSE';
    else,status='DESCRIPTIVE_GAIN';
    end
    out=struct('status',status,'planned',size(plan,1),'issued',nnz(rows(:,3)>0),...
        'scored',size(x,1),'missing',nnz(~ok),'coverage',covered,'worse',weak,...
        'absent_blocks',lost,'expected_offsets',k,'absent_offsets',k-numel(offsets),...
        'equal_unit_gain',gain,'equal_row_gain',rgain,'omit_unit',byUnit,...
        'omit_block',byBlock,'nonoverlap',subsets,'minimum',[u b o]);
end
function [g,r,count,means]=estimate(x,ids)
    means=NaN(numel(ids),1);
    for i=1:numel(ids)
        a=x(x(:,1)==ids(i),4);
        if ~isempty(a),means(i)=mean(a);assert(isfinite(means(i)));end
    end
    t=means(~isnan(means));count=numel(t);
    if isempty(t),g=NaN;r=NaN;
    else,g=mean(t);r=mean(x(:,4));assert(isfinite(g) && isfinite(r));
    end
end
function a=leave_out(x,keys,ids,col)
    a=zeros(numel(keys),5);
    for i=1:numel(keys)
        keep=ids;
        if col==1,keep=ids(ids~=keys(i));end
        w=x(x(:,col)~=keys(i),:);
        [g,r,n]=estimate(w,keep);
        a(i,:)=[keys(i) size(w,1) n g r];
    end
end
function r=min_valid(a,n)
    if isempty(a) || any(a(:,3)~=n),r=NaN;
    else,r=min(a(:,4));
    end
end
