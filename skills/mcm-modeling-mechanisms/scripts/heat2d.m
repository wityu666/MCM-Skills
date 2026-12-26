function out = heat2d(x,f,initial,k,c,h,ambient,dt,steps,b,source,keep_every,probe)
%HEAT2D Linear triangles and lumped backward Euler. MATLAB indices start at 1.
% c*u_t=k*Laplacian(u)+b*(ambient-u)+source, k*du/dn=h*(ambient-u).
% A conforming mesh without overlaps or crossing edges is required.
% h may be a scalar or nodal vector. probe = [1-based node, level].
    narginchk(9,13);
    if nargin<10, b=0; end
    if nargin<11, source=0; end
    if nargin<12, keep_every=steps; end
    if nargin<13, probe=[]; end
    args={k,c,ambient,dt,steps,b,keep_every};
    for j=1:numel(args)
        v=args{j};
        if ~isnumeric(v) || ~isscalar(v) || ~isreal(v) || ~isfinite(v)
            error('heat2d:input','Require finite real scalars.');
        end
    end
    k=double(k); c=double(c); ambient=double(ambient);
    b=double(b); dt=double(dt); steps=double(steps); keep_every=double(keep_every);
    if min([k c dt])<=0 || b<0 || min([steps keep_every])<1 || ...
            steps~=floor(steps) || keep_every~=floor(keep_every)
        error('heat2d:parameters','Invalid time, coefficient or step count.');
    end
    if ~isnumeric(x) || ~isnumeric(f) || ~ismatrix(x) || ~ismatrix(f) || ...
            ~isreal(x) || ~isreal(f) || any(~isfinite(x(:))) || any(~isfinite(f(:))) || ...
            size(x,2)~=2 || size(f,2)~=3 || isempty(f)
        error('heat2d:input','Use finite real 2D nodes and three-node elements.');
    end
    x=double(x); f=double(f); n=size(x,1);
    if size(unique(x,'rows'),1)~=n || any(f(:)<1 | f(:)>n | f(:)~=fix(f(:))) || numel(unique(f))~=n
        error('heat2d:mesh','Repeated or unused vertices or bad indices.');
    end
    u=x(f(:,2),:)-x(f(:,1),:); v=x(f(:,3),:)-x(f(:,1),:);
    d=u(:,1).*v(:,2)-u(:,2).*v(:,1);
    if any(~isfinite(d) | abs(d)<=128*eps*max(sum(u.^2,2),sum(v.^2,2)))
        error('heat2d:area','Degenerate triangle.');
    end
    f(d<0,:)=f(d<0,[1 3 2]);
    edges=[f(:,[1 2]);f(:,[2 3]);f(:,[3 1])];
    [~,id,ei]=unique(sort(edges,2),'rows');
    count=accumarray(ei,1);
    if any(count>2) || ~any(count==1) || size(unique(edges,'rows'),1)~=size(edges,1)
        error('heat2d:edge','Inconsistent mesh incidence.');
    end
    rim=edges(id(count==1),:);
    degree=accumarray(rim(:),1,[n 1]);
    if any(degree~=0 & degree~=2)
        error('heat2d:vertex','Pinched boundary.');
    end
    a=abs(d)/2;
    lengths=sqrt(sum((x(rim(:,2),:)-x(rim(:,1),:)).^2,2));
    volume=accumarray(f(:),repmat(a/3,3,1),[n 1]);
    perimeter=accumarray(rim(:),repmat(lengths/2,2,1),[n 1]);
    y=node_vector(initial,n);
    q=node_vector(source,n);
    h=node_vector(h,n);
    if any(h<0), error('heat2d:input','Negative nodal exchange.'); end
    crossing=[];
    if ~isempty(probe)
        if ~isnumeric(probe) || ~isreal(probe) || numel(probe)~=2 || ...
                any(~isfinite(probe)) || probe(1)~=fix(probe(1)) || probe(1)<1 || probe(1)>n
            error('heat2d:probe','Invalid probe node or level.');
        end
        node=double(probe(1)); level=double(probe(2));
        if y(node)==level
            crossing=struct('time',0,'temperature',y,'bracket',[0 0]);
        end
    end
    G=cell(1,3);
    for j=1:3
        G{j}=x(f(:,mod(j+1,3)+1),:)-x(f(:,mod(j,3)+1),:);
    end
    K=sparse(n,n);
    for i=1:3
        for j=1:3
            K=K+sparse(f(:,i),f(:,j),k*sum(G{i}.*G{j},2)./(4*a),n,n);
        end
    end
    m=c*volume; w=h.*perimeter+b*volume;
    A=K+spdiags(m/dt+w,0,n,n);
    if any(m<=0) || any(~isfinite(nonzeros(A)))
        error('heat2d:assembly','Invalid matrix scale.');
    end
    L=chol(A,'lower');
    at=unique([0:keep_every:steps steps]);
    U=zeros(numel(at),n);
    U(1,:)=y';
    energy=zeros(steps,3); idx=2;
    for j=1:steps
        z=L'\(L\(m.*y/dt+w*ambient+volume.*q));
        change=m'*(z-y);
        gain=dt*(w'*(ambient-z)+volume'*q);
        if any(~isfinite(z)) || ~isfinite(gain+change)
            error('heat2d:numerics','Nonfinite state or energy.');
        end
        energy(j,:)=[change gain change-gain];
        if ~isempty(probe) && isempty(crossing)
            left=y(node); right=z(node);
            if min(left,right)<=level && level<=max(left,right)
                a0=(level-left)/(right-left);
                crossing=struct('time',(j-1+a0)*dt,'temperature',(1-a0)*y+a0*z,'bracket',[j-1 j]);
            end
        end
        if j==at(idx)
            U(idx,:)=z'; idx=idx+1;
        end
        y=z;
    end
    out=struct('temperature',U,'time',at(:)*dt,'areas',volume,...
        'rim_weights',perimeter,'rim_edges',rim,'energy',energy,'crossing',crossing);
end

function a=node_vector(x,n)
    if ~isnumeric(x) || ~isreal(x) || any(~isfinite(x(:))) || ~isvector(x) || ...
            ~(isscalar(x) || numel(x)==n)
        error('heat2d:node','Use a finite scalar or one value per node.');
    end
    a=double(x(:));
    if isscalar(a), a=repmat(a,n,1); end
end
