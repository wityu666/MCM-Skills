function out = profile_calibration(x,y,law,shapeBounds,offsetBounds,amplitudeBounds,sigma,budget,xNew,gridPoints)
% Weighted, bounded separable regression. See profile-calibration.md.
% The shape profile is a numerical sensitivity set. No automatic confidence level.
if nargin < 9, xNew=[]; end
if nargin < 10, gridPoints=161; end
x=checkvec(x); y=checkvec(y); s=checkvec(sigma);
if isempty(xNew) && isnumeric(xNew) && isreal(xNew)
    z=zeros(0,1);
else
    z=checkvec(xNew);
end
kl=pair(shapeBounds); al=pair(offsetBounds); bl=pair(amplitudeBounds);
validateattributes(budget,{'numeric'},{'real','scalar','finite','nonnegative'});
validateattributes(gridPoints,{'numeric'},{'real','scalar','integer','>=',17,'<=',10001});
if ~ischar(law) || ~isrow(law) || kl(1)<=0 || kl(1)>=kl(2)
    error('profile_calibration:domain','Specify a family and distinct positive shape bounds.');
end
free=[al(1)<al(2),bl(1)<bl(2),true];
if numel(x)~=numel(y) || numel(s)~=numel(x) || numel(x)<sum(free) || any(s<=0)
    error('profile_calibration:data','Incorrect observation or scale vector.');
end
grid=linspace(kl(1),kl(2),double(gridPoints))';
w=1./(s.^2);
if any(~isfinite(w)) || any(w==0) || any(diff(grid)<=0) || ~isfinite(sum(w))
    error('profile_calibration:scale','Rescale data or bounds.');
end
curve(z,kl(1),law);
evalk=@(k) boxfit(curve(x,k,law),y,w,al,bl);
loss=@(k) costonly(evalk(k));
L=arrayfun(loss,grid);
mids=find(L(2:end-1)<=L(1:end-2) & L(2:end-1)<=L(3:end) & ...
    (L(2:end-1)<L(1:end-2) | L(2:end-1)<L(3:end)))+1;
span=max([L;sum((y./s).^2);realmin]);
flat=max(L)-min(L)<=128*eps*span;
if flat, mids=[]; end
if numel(mids)>256
    error('profile_calibration:oscillations','Use a narrower shape interval.');
end
minima=zeros(numel(mids),1);
for j=1:numel(mids)
    i=mids(j);
    minima(j)=golden(loss,grid(i-1),grid(i+1));
end
nodes=unique([grid;minima]);
values=arrayfun(loss,nodes);
[rss,ix]=min(values);
k=nodes(ix); best=evalk(k); a=best(2); b=best(3);
[phi,d]=curve(x,k,law);
J=[ones(size(x)) phi b*d]; J=bsxfun(@rdivide,J(:,free),s);
norms=sqrt(sum(J.^2,1)); norms(norms==0)=1;
scaled=bsxfun(@rdivide,J,norms);
if any(~isfinite(scaled(:))) || ~isfinite(span) || any(~isfinite(norms))
    error('profile_calibration:scale','Nonfinite Jacobian or scale.');
end
sing=svd(scaled,0);
rk=sum(sing>max(size(J))*eps*sing(1));
condition=[];
if rk==numel(sing), condition=sing(1)/sing(end); end
pars=[a;b;k]; bounds=[al';bl';kl']; names={'offset','amplitude','shape'}; active={};
for i=1:3
    if free(i) && min(abs(bounds(i,:)-pars(i)))<=1e-7*(bounds(i,2)-bounds(i,1))
        active{end+1}=names{i}; %#ok<AGROW>
    end
end
level=rss+double(budget);
if ~isfinite(level), error('profile_calibration:scale','Nonfinite level.'); end
ok=values<=level; left=find(ok & ~[false;ok(1:end-1)]); right=find(ok & ~[ok(2:end);false]);
parts=[nodes(left) nodes(right)];
for j=1:numel(left)
    i=left(j);
    if i>1, parts(j,1)=inside(nodes(i),nodes(i-1),loss,level); end
    i=right(j);
    if i<numel(nodes), parts(j,2)=inside(nodes(i),nodes(i+1),loss,level); end
end
support=unique([nodes(ok);parts(:)]);
touch=parts(1,1)<=kl(1) || parts(end,2)>=kl(2);
pred=a+b*curve(z,k,law); low=pred; high=pred;
if ~isempty(z)
    for j=1:numel(support)
        h=support(j);
        [lo,hi]=extremes(curve(x,h,law),curve(z,h,law),y,w,al,bl,level,evalk(h));
        low=min(low,lo); high=max(high,hi);
    end
end
fit=a+b*phi; resid=(fit-y)./s;
if any(~isfinite([L;fit;resid;parts(:);pred;low;high;sing]))
    error('profile_calibration:scale','Nonfinite fit. Change units.');
end
flags={};
if flat, flags{end+1}='FLAT'; end
if rk<numel(sing), flags{end+1}='RANK_DEFICIENT'; end
if ~isempty(condition) && condition>=1e6, flags{end+1}='ILL_CONDITIONED'; end
if ~isempty(active), flags{end+1}='ACTIVE_BOUND'; end
if touch, flags{end+1}='PROFILE_TOUCHES_BOUND'; end
if size(parts,1)>1, flags{end+1}='MULTIPLE_COMPONENTS'; end
if strcmp(law,'sine') && max(abs(x))*max(diff(grid))>pi/6
    flags{end+1}='COARSE_OSCILLATIONS';
end
status='INTERIOR';
if ~isempty(flags), status='LIMITED'; end
out=struct('parameters',pars,'rss',rss,'fitted',fit,'residuals',resid,...
    'dof',numel(y)-sum(free),'rank',rk,'scaled_singular',sing,...
    'scaled_condition',condition,'active',{active},'flags',{flags},'status',status,...
    'grid',grid,'profile',L,'shape_components',parts,'support_grid',support,'level',level,...
    'predictions',pred,'lower',low,'upper',high,'outside',z<min(x)|z>max(x),...
    'profile_minima',numel(minima));
end

function v=checkvec(v)
validateattributes(v,{'numeric'},{'real','vector','finite','nonempty'});
v=double(v(:));
end

function p=pair(p)
p=checkvec(p);
if numel(p)~=2 || p(1)>p(2), error('profile_calibration:bounds','Expected ordered pair.'); end
end

function [phi,d]=curve(x,k,law)
switch law
    case 'power'
        if any(x<=0), error('profile_calibration:x','Require positive inputs.'); end
        phi=x.^k; d=phi.*log(x);
    case {'rise','decay'}
        if any(x<0), error('profile_calibration:x','Require nonnegative inputs.'); end
        if strcmp(law,'rise')
            phi=-expm1(-k*x); d=x.*exp(-k*x);
        else
            phi=exp(-k*x); d=-x.*phi;
        end
    case 'gaussian'
        phi=exp(-0.5*(x/k).^2); d=(x/k).^2.*phi/k;
    case 'sine'
        phi=sin(k*x); d=x.*cos(k*x);
    otherwise
        error('profile_calibration:law','Unknown shape family.');
end
if any(~isfinite(phi)), error('profile_calibration:scale','Rescale reference inputs.'); end
end

function o=boxfit(p,y,w,al,bl)
s=sum(w); u=(w'*p)/s; v=(w'*y)/s; den=w'*(p-u).^2; ss=w'*(p.^2);
options=zeros(5,2); j=0;
if den>0
    b=(w'*((p-u).*(y-v)))/den; a=v-u*b;
    if b>=bl(1) && b<=bl(2) && a>=al(1) && a<=al(2)
        j=j+1; options(j,:)=[a,b];
    end
end
for i=1:2
    a=al(i); b=bl(1);
    if ss>0, b=max(bl(1),min(bl(2),(w'*(p.*(y-a)))/ss)); end
    j=j+1; options(j,:)=[a,b];
end
for i=1:2
    b=bl(i); j=j+1; options(j,:)=[max(al(1),min(al(2),v-u*b)),b];
end
options=options(1:j,:);
r=bsxfun(@minus,bsxfun(@plus,p*options(:,2)',options(:,1)'),y);
score=w'*(r.^2);
if any(~isfinite(score)), error('profile_calibration:scale','Rescale terms.'); end
tmp=sortrows([score(:),options],[1 2 3]); o=tmp(1,:);
end

function f=costonly(a)
f=a(1);
end

function k=golden(loss,a,b)
g=(sqrt(5)-1)/2; p=b-g*(b-a); q=a+g*(b-a);
for j=1:76
    if loss(p)<=loss(q)
        b=q; q=p; p=b-g*(b-a);
    else
        a=p; p=q; q=a+g*(b-a);
    end
    if b-a<=8*eps*max([abs(a),abs(b),realmin]), break; end
end
z=[a;p;q;b]; [~,i]=min(arrayfun(loss,z)); k=z(i);
end

function a=inside(a,b,loss,level)
for j=1:55
    mid=a+(b-a)/2;
    if loss(mid)<=level, a=mid; else, b=mid; end
end
end

function [lo,hi]=extremes(p,q,y,w,al,bl,level,best)
lo=best(2)+best(3)*q; hi=lo;
s=sum(w); ss=w'*(p.^2); u=(w'*p)/s; v=(w'*y)/s; den=w'*((p-u).^2);
for i=1:2
    a=al(i);
    if ss>0, b=(w'*(p.*(y-a)))/ss; else, b=bl(1); end
    room=level-w'*((a+b*p-y).^2);
    if room>=0
        if ss>0, d=sqrt(room/ss); else, d=bl(2)-bl(1); end
        x=max(bl(1),b-d); z=min(bl(2),b+d);
        if x<=z
            r=a+x*q; t=a+z*q;
            lo=min(lo,min(r,t)); hi=max(hi,max(r,t));
        end
    end
    b=bl(i); a=v-u*b; room=level-w'*((a+b*p-y).^2);
    if room>=0
        d=sqrt(room/s); x=max(al(1),a-d); z=min(al(2),a+d);
        if x<=z, lo=min(lo,x+b*q); hi=max(hi,z+b*q); end
    end
end
if den>0 && al(1)<al(2) && bl(1)<bl(2)
    b0=(w'*((p-u).*(y-v)))/den; a0=v-u*b0;
    room=level-w'*((a0+b0*p-y).^2);
    if room>=0
        r=q-u; factor=sqrt(room./(1/s+r.^2/den));
        for sign=[-1 1]
            b=b0+sign*factor.*r/den; a=v+sign*factor/s-u*b;
            pick=a>=al(1) & a<=al(2) & b>=bl(1) & b<=bl(2);
            vals=a+b.*q;
            lo(pick)=min(lo(pick),vals(pick));
            hi(pick)=max(hi(pick),vals(pick));
        end
    end
end
end
