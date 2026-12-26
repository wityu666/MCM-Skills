function out=vote_replay(scores,shares,weight,tie,bottom)
%VOTE_REPLAY Reuse full shares for rank and percentage rules on one lineup.
% Indices start at one. With multiple exits save_exit is empty by construction.
    narginchk(2,5);
    if nargin<3, weight=.5; end
    if nargin<4, tie='fans'; end
    if nargin<5, bottom=1; end
    n=numel(scores);
    if ~realdata(scores) || ~isvector(scores) || n<2 || any(scores(:)<0) || max(scores)<=0 || ...
            ~realdata(shares) || ~ismatrix(shares) || size(shares,2)~=n || isempty(shares) || ...
            any(shares(:)<0 | shares(:)>1) || ~realdata(weight) || ~isscalar(weight) || ...
            weight<0 || weight>1 || ~ischar(tie) || ~isrow(tie) || ~any(strcmp(tie,{'fans','judges'})) || ...
            ~realdata(bottom) || ~isscalar(bottom) || bottom~=fix(bottom) || bottom<1 || bottom>=n
        error('vote_replay:input','Invalid score, share, exit count, weight or tie rule.');
    end
    x=double(scores(:)'); v=double(shares); bottom=double(bottom); weight=double(weight);
    if ~isfinite(sum(x)) || any(abs(sum(v,2)-1)>1e-10) || any(any(diff(sort(v,2),1,2)==0))
        error('vote_replay:shares','Check scale, normalization and strict voter ranks.');
    end
    j=x/sum(x);
    jr=zeros(1,n);
    for i=1:n
        jr(i)=1+sum(x>x(i))+(sum(x==x(i))-1)/2;
    end
    [~,ix]=sort(v,2,'descend'); [~,fr]=sort(ix,2);
    other=-v;
    if strcmp(tie,'judges'), other=repmat(-x,size(v,1),1); end
    a=outcomes(-bsxfun(@plus,weight*j,(1-weight)*v),other,v,x,bottom);
    b=outcomes(bsxfun(@plus,jr,fr),other,v,x,bottom);
    out=struct('share',a,'rank',b,'disagree',any(a.exits~=b.exits,2),'judge_ranks',jr,'fan_ranks',fr);
end
function z=outcomes(loss,other,v,x,k)
    m=size(v,1); n=size(v,2); order=zeros(m,n);
    for i=1:m
        [~,o]=sortrows([loss(i,:)' other(i,:)' -v(i,:)']);
        order(i,:)=o';
    end
    alternate=[];
    if k==1
        alternate=order(:,end);
        second=order(:,end-1);
        use=x(second)<x(alternate);
        alternate(use)=second(use);
    end
    z=struct('order',order,'exits',sort(order(:,end-k+1:end),2),'save_exit',alternate);
end
function ok=realdata(x)
    ok=isnumeric(x) && isreal(x) && all(isfinite(x(:)));
end
