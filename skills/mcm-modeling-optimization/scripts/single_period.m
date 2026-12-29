function r=single_period(y,under,over,options,weights)
%SINGLE_PERIOD Rows: quantity, expected loss, excess units, missed units.
    narginchk(3,5);
    validateattributes(y,{'double'},{'vector','real','nonnegative','nonempty','finite'});
    validateattributes(under,{'double'},{'real','positive','scalar','finite'});
    validateattributes(over,{'double'},{'real','positive','scalar','finite'});
    assert(isfinite(under+over));y=y(:);
    if nargin<4,options=unique(y);end
    if nargin<5,weights=ones(size(y))/numel(y);end
    validateattributes(options,{'double'},{'vector','real','finite','nonnegative','nonempty'});
    validateattributes(weights,{'double'},{'vector','real','finite','nonnegative','numel',numel(y)});
    p=weights(:);assert(abs(sum(p)-1)<=1e-10);p=p/sum(p);
    values=unique(options(:));
    if nargin<4
        [sx,ix]=sort(y);
        pos=find(cumsum(p(ix))>=under/(under+over),1);
        if isempty(pos),pos=find(p(ix)>0,1,'last');end
        values=sx(pos);
    end
    rows=zeros(numel(values),4);
    for j=1:numel(values)
        q=values(j);w=sum(p.*max(q-y,0));d=sum(p.*max(y-q,0));
        rows(j,:)=[q over*w+under*d w d];
    end
    assert(all(isfinite(rows(:))));
    [loss,ix]=min(rows(:,2));
    r=struct('n',numel(y),'critical_probability',under/(under+over),'restricted',nargin>=4,...
        'chosen',rows(ix,1),'expected_loss',loss,'rows',rows);
end
