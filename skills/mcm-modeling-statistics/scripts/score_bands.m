function out=score_bands(actual,bands,groups,alpha)
%SCORE_BANDS Direction, width and interval score for each predeclared group.
% NaN means no outcome or, for a pair of NaNs, no issued interval.
    narginchk(3,4);
    if nargin<4,alpha=.1;end
    validateattributes(alpha,{'double'},{'real','finite','scalar','>',0,'<',1});
    assert(isa(actual,'double') && isreal(actual) && (isvector(actual)||isempty(actual)));
    y=actual(:);n=numel(y);
    assert(isa(bands,'double') && isreal(bands) && isequal(size(bands),[n 2]));
    assert(isnumeric(groups) && isreal(groups) && numel(groups)==n && (isvector(groups)||isempty(groups)));
    groups=groups(:);
    assert(all(isfinite(groups)) && all(groups==fix(groups)));
    noLabel=isnan(y);
    assert(all(noLabel | (isfinite(y) & y>=0 & y==fix(y) & y<2^52)));
    lo=bands(:,1);hi=bands(:,2);
    assert(isequal(isnan(lo),isnan(hi)));
    ok=~isnan(lo);
    assert(all(isfinite(lo(ok)) & isfinite(hi(ok)) & lo(ok)>=0 & hi(ok)>=lo(ok)));
    tags=unique(groups); summaries=cell(numel(tags),1);
    for i=1:numel(tags)
        summaries{i}=tally(y,lo,hi,groups==tags(i),alpha);
    end
    out=struct('overall',tally(y,lo,hi,true(n,1),alpha),'labels',tags,'groups',{summaries});
end

function q=tally(y,lo,hi,mask,alpha)
    eligible=mask & ~isnan(lo) & ~isnan(y);
    k=sum(eligible);
    q=struct('n',sum(mask),'scored',k,'missing_outcome',sum(mask & isnan(y)), ...
        'missing_interval',sum(mask & isnan(lo)),'below',NaN,'above',NaN,...
        'covered',NaN,'coverage',NaN,'width',NaN,'score',NaN);
    if k
        y=y(eligible);lo=lo(eligible);hi=hi(eligible);
        widths=hi-lo;loss=widths+2/alpha*max(0,max(lo-y,y-hi));
        assert(all(isfinite(loss)));
        q.below=sum(y<lo);q.above=sum(y>hi);
        q.covered=k-q.below-q.above;q.coverage=q.covered/k;
        q.width=safe_mean(widths);q.score=safe_mean(loss);
    end
end

function a=safe_mean(x)
    m=max(x);a=0;
    if m>0,a=m*mean(x/m);end
end
