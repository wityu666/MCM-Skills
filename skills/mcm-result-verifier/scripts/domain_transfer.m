function out=domain_transfer(domains,candidate,references,tolerance)
%DOMAIN_TRANSFER Cross-domain ratios with explicit missing and zero baselines.
% Each row gives path, last block and endpoint MAE, in the same units and
% on the same keys across methods. One horizon per call. No model selection.
    narginchk(3,4);
    if nargin<4,tolerance=0;end
    validateattributes(tolerance,{'numeric'},{'real','scalar','nonnegative','finite'});
    assert(iscell(domains) && isvector(domains) && ~isempty(domains));
    for j=1:numel(domains)
        k=domains{j};
        assert(ischar(k) && isrow(k) && ~isempty(k) && strcmp(k,strtrim(k)) && all(k>=32) && all(k~=127));
    end
    assert(numel(unique(domains))==numel(domains));
    assert(iscell(references) && isvector(references) && numel(references)>=2);
    n=numel(domains);
    validateattributes(candidate,{'numeric'},{'real','size',[n 3]});
    candidate=double(candidate);
    valid=~all(isnan(candidate),2);
    mask=repmat(~valid,1,3);
    assert(isequal(isnan(candidate),mask) && all(candidate(~mask)>=0) && ~any(isinf(candidate(:))));
    for j=1:numel(references)
        v=references{j};
        validateattributes(v,{'numeric'},{'real','size',[n 3]});
        assert(isequal(isnan(v),mask) && all(v(~mask)>=0) && ~any(isinf(v(:))));
        if j==1
            primary=double(v);
            best=primary;
        else
            best=min(best,double(v));
        end
    end
    best(mask)=NaN;
    tol=double(tolerance);
    out=struct('domains',{domains},'scored',sum(valid),'planned',n,'valid',valid,...
        'references',numel(references),'tolerance',tol,'best_observed',best,...
        'primary',analyzeLoss(candidate,primary,valid,tol),...
        'strongest',analyzeLoss(candidate,best,valid,tol));
end
function r=analyzeLoss(y,b,valid,tol)
    eq=y==b; worse=y>b; bad=(b==0)&worse;
    active=b>0 & repmat(valid,1,3);
    ratio=NaN(size(y));
    ratio(active)=y(active)./b(active);
    assert(all(isfinite(ratio(active))));
    complete=valid & all(active,2);
    full=all(complete);
    over=bad | (ratio>1+tol);
    if ~any(valid)
        status='NO_DATA';
    elseif any(bad(:))
        status='ZERO_REFERENCE_LOSS';
    elseif any(over(:))
        status='EXCESS';
    elseif ~all(valid)
        status='INCOMPLETE';
    elseif ~full
        status='ZERO_TIE';
    else
        status='WITHIN_LIMIT';
    end
    largest=NaN(size(valid));
    means=NaN(1,3); worst=[];
    if any(complete)
        values=ratio(complete,:);
        largest(complete)=max(values,[],2);
        scale=max(values,[],1);scale(scale==0)=1;
        means=mean(bsxfun(@rdivide,values,scale),1).*scale;
        worst=max(largest(complete));
    end
    r=struct('ratio',ratio,'complete',complete,'ratio_domains',sum(complete), ...
        'max_ratio',largest,'equal',eq,'worse',worse,'zero_loss',bad,'zero_tie',(b==0)&eq, ...
        'exceeds',over,'observed_mean',means,'worst_observed',worst, ...
        'all_observed',all(valid),'complete_comparison',full, ...
        'within_limit',full && ~any(over(:)),'status',status);
end
