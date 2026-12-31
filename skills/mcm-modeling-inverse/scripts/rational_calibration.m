function out=rational_calibration(x,y,starts,sigma,xNew,margin,gridFactor)
%RATIONAL_CALIBRATION Cubic/cubic regression on the original response scale.
% Use independent starts, one per row, numerator first. The denominator has
% constant one. Damped least squares and conditional elimination are local.
if nargin<5, xNew=[]; end
if nargin<6, margin=1e-8; end
if nargin<7, gridFactor=4; end
validateattributes(x,{'double'},{'vector','nonempty','real','finite'});
validateattributes(y,{'double'},{'vector','real','finite','numel',numel(x)});
validateattributes(sigma,{'double'},{'vector','positive','finite','real','numel',numel(x)});
validateattributes(starts,{'double'},{'2d','real','finite','nonempty','ncols',7});
if ~isempty(xNew)
    validateattributes(xNew,{'double'},{'vector','real','finite'});
end
validateattributes(margin,{'double'},{'real','scalar','positive','finite','<',1});
x=x(:);y=y(:);s=sigma(:);z=xNew(:);
support=support_gaps(x,z,gridFactor);
if support.distinct<7, error('rational_calibration:span','Use at least seven distinct abscissae.');end
scale=max(abs(x)); M=basis(x/scale); U=scale.^[0;1;2;3;1;2;3];
if any(~isfinite(U) | U==0), error('rational_calibration:units','Rescale predictors.');end
loss=Inf; p=[]; selected=[]; count=0;
blank=struct('start',0,'method','','eligible',false,'code',-1,'calls',0,'rss',NaN,'train_margin',NaN);
attempts=repmat(blank,2*size(starts,1),1);
methods={'joint','profiled'};
for j=1:size(starts,1)
    for mode=1:2
        count=count+1; attempts(count).start=j; attempts(count).method=methods{mode};
        init=starts(j,:)'.*U;
        if mode==2, init=init(5:7); end
        [active,score,iter,ok]=fitone(M,y,s,init,mode);
        attempts(count).calls=iter;
        attempts(count).rss=score;
        if ~ok, continue; end
        gap=separation(active(5:7),min(x)/scale,max(x)/scale);
        attempts(count).code=1; attempts(count).train_margin=gap;
        if gap<=margin, continue; end
        attempts(count).eligible=true;
        if score<loss, loss=score; p=active; selected=count; end
    end
end
out=struct('status','NO_ADMISSIBLE_FIT','attempts',attempts,'parameters',[],'predictions',[],'support',support);
if isempty(p),return;end
[~,~,fit,J]=objective(M,y,s,p,1);
magn=sqrt(sum(J.^2,1));magn(magn==0)=1;
[~,D,W]=svd(bsxfun(@rdivide,J,magn),0);v=diag(D);
rk=sum(v>v(1)*max(size(J))*eps); dof=numel(x)-7;condNum=[];standard=[];
if rk==7
    condNum=v(1)/v(end);
    if dof>0
        C=bsxfun(@rdivide,bsxfun(@rdivide,W,v'),magn'.*U);
        standard=sqrt(sum(C.^2,2))*sqrt(loss/dof);
    end
end
flag={};
if rk<7, flag{end+1}='RANK_DEFICIENT';end
if dof==0, flag{end+1}='NO_RESIDUAL_DF';end
if ~isempty(condNum) && condNum>1e6, flag{end+1}='ILL_CONDITIONED';end
good=attempts([attempts.eligible]);
if numel(unique({good.method}))<2,flag{end+1}='NO_SECOND_FIT';end
if max([good.rss])>loss+1e-7*max(1,loss),flag{end+1}='LOCAL_SOLUTIONS';end
if any(support.wide),flag{end+1}='INTERIOR_GAP';end
if any(support.outside),flag{end+1}='EXTRAPOLATION';end
region=[x;z]/scale;clearance=separation(p(5:7),min(region),max(region));
if clearance<=margin
    flag{end+1}='POLE_RISK';
else
    A=basis(z/scale); out.predictions=(A*p(1:4))./(1+A(:,2:4)*p(5:7));
end
if any(~isfinite([p./U;standard;fit;out.predictions;loss]))
    error('rational_calibration:scale','Nonfinite values. Check units.');
end
out.parameters=p./U;out.rank=rk;out.scaled_condition=condNum;out.dof=dof;
out.standard_errors=standard;out.fitted=fit;out.rss=loss;out.selected=selected;out.flags=flag;
out.denominator_margin=clearance;out.scale=scale;out.status='INTERIOR';
if ~isempty(flag),out.status='LIMITED';end
end

function M=basis(x)
M=[ones(numel(x),1),x,x.^2,x.^3];
end

function v=separation(d,lo,hi)
h=roots([3*d(3),2*d(2),d(1)]);
idx=abs(imag(h))<=1e-10 & real(h)>lo & real(h)<hi;
points=[lo;hi;real(h(idx))]; A=basis(points);
term=bsxfun(@times,A(:,2:4),d'); vals=1+sum(term,2);
v=max([0;min(vals);-max(vals)])/(1+max(sum(abs(term),2)));
if ~isfinite(v), error('rational_calibration:scale','Invalid interval.'); end
end

function [cost,p,f,J]=objective(M,y,s,u,mode)
cost=Inf;p=[];f=[];J=[];V=M(:,2:4);
if any(~isfinite(u)),return;end
d=u(end-2:end);den=1+V*d;
if any(abs(den)<=realmin) || any(~isfinite(den)), return; end
A=bsxfun(@rdivide,M,den.*s);
if any(~isfinite(A(:))),return;end
if mode==2
    if rank(A)<4,return;end
    p=[A\(y./s);d];
else
    p=u;
end
f=(M*p(1:4))./den;
cost=sum(((f-y)./s).^2);
if nargout>=4
    J=[A,bsxfun(@times,-f,A(:,2:4))];
    if mode==2
        % Exact variable-projection differential for the weighted residual.
        [Q,R]=qr(A,0);
        J=J(:,5:7)-Q*(Q'*J(:,5:7));
        residual=(f-y)./s;
        for k=1:3
            deriv=bsxfun(@times,-V(:,k)./den,A);
            J(:,k)=J(:,k)-Q*(R'\(deriv'*residual));
        end
    end
end
end

function [p,cost,iter,ok]=fitone(M,y,s,u,mode)
lambda=1e-3; ok=false; cost=Inf;p=[];
for iter=1:750
    [cost,p,f,J]=objective(M,y,s,u,mode);
    if ~isfinite(cost) || any(~isfinite(J(:))), return; end
    scale=sqrt(sum(J.^2,1))';scale(scale==0)=1;
    design=bsxfun(@rdivide,J,scale'); residual=(f-y)./s;
    if norm(design'*residual,Inf)<=1e-10*(1+sqrt(cost)),ok=true;return;end
    move=[design;sqrt(lambda)*eye(numel(u))]\[-residual;zeros(numel(u),1)];
    v=u+move./scale;
    next=objective(M,y,s,v,mode);
    if next<cost
        u=v;lambda=max(1e-15,lambda/4);
        if cost-next<=1e-14*max(1,cost)
            [cost,p]=objective(M,y,s,u,mode);ok=true;return;
        end
    else
        lambda=lambda*7;
        if lambda>1e12
            ok=norm(design'*residual,Inf)<=1e-6*(1+sqrt(cost));return;
        end
    end
end
end
