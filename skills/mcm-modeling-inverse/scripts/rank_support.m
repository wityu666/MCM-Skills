function result=rank_support(ranks,focal,tie)
%RANK_SUPPORT Count strict fan orders giving last or bottom-two membership.
% Supply judge ranks including ties. Both positions and indices start at 1.
% n<=18 keeps all required integer counts below flintmax for exact doubles.
    narginchk(2,3);
    if nargin<3, tie='fans'; end
    n=numel(ranks);
    if ~isnumeric(ranks) || ~isreal(ranks) || ~isvector(ranks) || n<2 || n>18 || ...
            any(~isfinite(ranks(:))) || ~isnumeric(focal) || ~isscalar(focal) || ...
            ~isreal(focal) || ~isfinite(focal) || focal~=fix(focal) || focal<1 || focal>n
        error('rank_support:input','Expected 2 to 18 ranks and a one-based focal index.');
    end
    r=double(ranks(:)); focal=double(focal);
    if any(r<1 | r>n | 2*r~=fix(2*r)) || ~ischar(tie) || ...
            ~isrow(tie) || ~any(strcmp(tie,{'judges','fans'}))
        error('rank_support:rule','Require ranks in half steps and the tie convention.');
    end
    rivals=r; rivals(focal)=[];
    last=zeros(1,n); pair=zeros(1,n);
    for t=1:n
        other=1:n; other(t)=[];
        sumr=bsxfun(@plus,rivals,other); threshold=r(focal)+t;
        if strcmp(tie,'fans')
            wins=bsxfun(@and,sumr==threshold,other<t);
        else
            wins=bsxfun(@and,sumr==threshold,rivals<r(focal));
        end
        sizes=sort(sum(sumr<threshold | wins,2));
        last(t)=ways(sizes);
        relaxed=0;
        for i=1:n-1
            sub=sizes; sub(i)=[];
            relaxed=relaxed+ways(sub);
        end
        pair(t)=relaxed-(n-2)*last(t);
    end
    if any(last<0 | pair<last | pair>factorial(n-1))
        error('rank_support:invariant','Invalid order counts.');
    end
    result=struct('total',factorial(n),'last',sum(last),'bottom_two',sum(pair),...
                  'last_by_rank',last,'bottom_two_by_rank',pair);
end
function v=ways(b)
    v=1;
    for i=1:numel(b)
        v=v*max(0,b(i)-i+1);
    end
end
