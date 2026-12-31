function out=support_gaps(x,query,multiple)
%SUPPORT_GAPS Distinguish outside, measured and sparsely bracketed inputs.
if nargin<3, multiple=4; end
validateattributes(x,{'double'},{'real','finite','vector','nonempty'});
if ~isempty(query),validateattributes(query,{'double'},{'real','finite','vector'});end
validateattributes(multiple,{'double'},{'real','finite','scalar','>=',1});
u=unique(x(:)); z=query(:);
d=diff(u); med=[];largest=[]; globalGap=false(size(z));local=NaN(size(z));
if any(~isfinite(d)),error('support_gaps:units','Rescale the predictor.');end
outside=z<u(1) | z>u(end);exact=ismember(z,u);gap=zeros(size(z));
if ~isempty(d)
    med=median(d);largest=max(d);
    for j=find(~outside & ~exact)'
        k=find(u<z(j),1,'last');gap(j)=d(k);
        nearby=[d(max(1,k-2):k-1);d(k+1:min(end,k+2))];
        if numel(nearby)>=2,local(j)=median(nearby);end
    end
    globalGap=gap./med>multiple;
end
localGap=gap./local>multiple;wide=globalGap|localGap;
out=struct('distinct',numel(u),'min',u(1),'max',u(end),'typical',med,'largest',largest,...
    'exact',exact,'outside',outside,'spacing',gap,'wide',wide,'multiple',multiple,...
    'global_gap',globalGap,'local_gap',localGap,'local_typical',local);
end
