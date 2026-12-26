function out = ordered_schedule(lags,duration,horizon,pattern,prefix)
%ORDERED_SCHEDULE Earliest feasible starts under adjacent lag constraints.
% Start ticks and type labels start at 1. Inf forbids the directed transition.
% duration is elapsed time to completion. pattern is a logical periodic mask.
% Provide an optional fixed prefix of [tick,type] rows. See the proof in the card.
    narginchk(3,5);
    n=numel(duration);
    if nargin<4, pattern=true(1,n); end
    if nargin<5, prefix=zeros(0,2); end
    if ~nonneg(horizon) || ~isscalar(horizon) || horizon<1 || horizon>=2^50 || ...
            ~nonneg(duration) || ~isvector(duration) || ~n || any(duration(:)>=2^50)
        error('ordered_schedule:time','Invalid horizon or durations.');
    end
    if ~isnumeric(lags) || ~isreal(lags) || ~isequal(size(lags),[n n]) || ...
            any(isnan(lags(:)) | lags(:)<0 | lags(:)~=floor(lags(:)))
        error('ordered_schedule:lag','Invalid lag matrix.');
    end
    if ~islogical(pattern) || ~ismatrix(pattern) || size(pattern,2)~=n || isempty(pattern) || ...
            ~nonneg(prefix) || ~ismatrix(prefix) || size(prefix,2)~=2
        error('ordered_schedule:mask','Invalid mask or prefix.');
    end
    a=double(lags); d=double(duration(:)); horizon=double(horizon);
    prefix=double(prefix); p=size(prefix,1); m=size(pattern,1);
    z=(a==0); deg=sum(z,1);
    for i=1:n
        k=find(deg==0,1);
        if isempty(k), error('ordered_schedule:cycle','Zero-lag cycle.'); end
        deg(k)=-1;
        deg=deg-z(k,:);
    end
    for r=1:p
        t=prefix(r,1); u=prefix(r,2);
        if u<1 || u>n || t<1 || t+d(u)>horizon || ~pattern(mod(r-1,m)+1,u) || ...
                (r>1 && t-prefix(r-1,1)<a(prefix(r-1,2),u))
            error('ordered_schedule:prefix','Infeasible fixed prefix.');
        end
    end
    last=inf(n,1);
    if p, last(prefix(end,2))=prefix(end,1); end
    back=cell(0,1);
    for r=p+1:n*horizon
        if r==1
            now=ones(n,1); parent=zeros(n,1);
        else
            [temp,parent]=min(bsxfun(@plus,a,last),[],1);
            now=temp(:);
        end
        now(now+d>horizon | ~pattern(mod(r-1,m)+1,:)')=inf;
        if all(isinf(now)), break; end
        back{end+1,1}=parent(:); %#ok<AGROW>
        last=now;
    end
    k=numel(back);
    s=[prefix;zeros(k,2)];
    if k>0
        [t,j]=min(last);
        for r=k:-1:1
            s(p+r,:)=[t j];
            i=back{r}(j);
            if i>0, t=t-a(i,j); end
            j=i;
        end
    end
    out=struct('count',p+k,'added',k,'schedule',s);
end

function ok=nonneg(x)
    ok=isnumeric(x) && isreal(x) && all(isfinite(x(:))) && all(x(:)>=0 & x(:)==floor(x(:)));
end
