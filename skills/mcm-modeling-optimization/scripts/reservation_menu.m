function out=reservation_menu(capacity,states,costs)
%RESERVATION_MENU Exact finite-state expectations for a common presale limit.
% states rows [weight demand show accept ownSlots otherSlots].
% costs [netPerSale perService fixed own other residual], including refunds.
% mean cols [sold served excess P(excess) volunteers outside residual net].
% conditional dimensions: state, action, output. extra is a zero-based count.
    narginchk(3,3);
    if ~numeric_ok(capacity) || ~isscalar(capacity) || capacity<1 || ...
            capacity~=floor(capacity) || capacity>2000 || ~numeric_ok(states) || ...
            isempty(states) || ~ismatrix(states) || size(states,2)~=6 || ...
            ~numeric_ok(costs) || ~isvector(costs) || numel(costs)~=6
        error('reservation_menu:input','Invalid capacity, states or costs.');
    end
    n=double(capacity); s=double(states); c=double(costs(:));
    z=s(:,[2 5 6]); p=s(:,[1 3 4]);
    if any(s(:)<0) || any(p(:)>1) || abs(sum(s(:,1))-1)>1e-12 || ...
            any(z(:)~=floor(z(:)) | z(:)>2000) || any(c(2:end)<0)
        error('reservation_menu:states','Invalid weights, probabilities, counts or costs.');
    end
    extra=(0:max(0,max(s(:,2))-n))';
    detail=zeros(size(s,1),numel(extra),8); agg=zeros(numel(extra),8);
    for i=1:size(s,1)
        d=s(i,2); y=(0:d)'; sold=min(n+extra,d); b=max(0,y-n);
        v=dist_table(d,s(i,4));
        avail=bsxfun(@min,min(b,s(i,5)),y');
        other=min(bsxfun(@minus,b,avail),s(i,6));
        own=sum(v.*avail,2); partner=sum(v.*other,2);
        show=dist_table(d,s(i,3));
        m=show(sold+1,:)*[min(y,n),b,b>0,own,partner,b-own-partner];
        net=sold*c(1)-c(3)-m(:,[1 4 5 6])*c([2 4 5 6]);
        row=[sold,m,net];
        detail(i,:,:)=reshape(row,1,numel(extra),8);
        agg=agg+s(i,1)*row;
    end
    if any(~isfinite(detail(:))) || any(~isfinite(agg(:)))
        error('reservation_menu:scale','Rescale account entries.');
    end
    out=struct('extra',extra,'mean',agg,'conditional',detail);
end
function a=dist_table(n,p)
    a=zeros(n+1); a(1,1)=1;
    for i=1:n
        a(i+1,1:i)=(1-p)*a(i,1:i);
        a(i+1,2:i+1)=a(i+1,2:i+1)+p*a(i,1:i);
    end
end
function ok=numeric_ok(x)
    ok=isnumeric(x) && isreal(x) && all(isfinite(x(:)));
end
