function out=panel_reversion(history,horizon,bounds,delay,pointLimit,pooling)
%PANEL_REVERSION Conditional path using a common, aligned released prefix.
% Rows are units. Columns are equally spaced past years in the same units.
% For as-of handling of releases and missing cells, use issue_panel first.
if nargin<4, delay=0; end
if nargin<5, pointLimit=[]; end
if nargin<6, pooling='repeatability'; end
validateattributes(history,{'numeric'},{'finite','real','2d','nonempty'});
validateattributes(horizon,{'numeric'},{'finite','integer','positive','scalar','<',2^53});
validateattributes(delay,{'numeric'},{'finite','integer','nonnegative','scalar','<',2^53});
validateattributes(bounds,{'numeric'},{'vector','numel',2,'real','finite'});
if ~isempty(pointLimit)
    validateattributes(pointLimit,{'numeric'},{'scalar','finite','real','nonnegative'});
    pointLimit=double(pointLimit);
end
[n,m]=size(history); x=double(history); h=double(horizon); d=double(delay);
lo=double(bounds(1)); hi=double(bounds(2));
if n<2 || m<10 || d+h>=2^53 || lo>=hi || ~isfinite(hi-lo) || min(x(:))<lo || max(x(:))>hi
    error('panel_reversion:inputs','Check support, number of observations or horizons.');
end
steps=(1:h)+d;
base=min(x(:)); width=max(x(:))-base;
if width==0, width=1; end
last=x(:,end);
xx=(x-base)/width;
common=median(xx,1); z=bsxfun(@minus,xx,common);
[poolpath,~,r0]=level(common,steps);
[unit,p,rho]=level(z,steps);
q=floor(m/3); a=mean(z(:,1:q),2); b=mean(z(:,end-q+1:end),2);
den=a'*a+b'*b;
agreement=[];
if den>0, agreement=min(1,max(-1,2*(a'*b)/den)); end
switch pooling
    case 'spread'
        v=mean(mean(z,2).^2);
        noise=mean(median(abs(diff(z,1,2)),2).^2);
        w=0;
        if v+noise>0, w=v/(v+3*noise); end
    case 'repeatability'
        w=0;
        if ~isempty(agreement), w=max(0,agreement)^2; end
    otherwise
        error('panel_reversion:pool','Use spread or repeatability.');
end
raw=base+width*bsxfun(@plus,poolpath,(w+(1-w)*p).*unit);
path=max(lo,min(hi,raw));
if ~isempty(pointLimit)
    path=bsxfun(@plus,last,max(-pointLimit,min(pointLimit,bsxfun(@minus,path,last))));
    path=max(lo,min(hi,path));
end
if all(all(bsxfun(@eq,x,last))), path=repmat(last,1,h); end
delta=abs(bsxfun(@minus,path,last)); center=base+width*poolpath;
if any(~isfinite([raw(:);delta(:);center(:);mean(delta,2)]))
    error('panel_reversion:scale','Rescale inputs.');
end
out=struct('status','CANDIDATE','path',path,'units',n,'years',m,'horizon',h,'delay',d,...
    'reference',last,'center',center,'common_persistence',r0,'unit_persistence',rho,...
    'cross_epoch_agreement',agreement,'retention_floor',w,'pooling',pooling,...
    'point_limit',pointLimit,'point_bound',max(delta,[],2),'mae_penalty_bound',mean(delta,2),...
    'terminal_penalty_bound',delta(:,end),'clipped',raw<lo|raw>hi,'steps',steps);
end

function [y,p,rho]=level(z,steps)
a=mean(z,2); u=bsxfun(@minus,z,a);
v=sum(u(:,1:end-1).^2,2); num=sum(u(:,1:end-1).*u(:,2:end),2);
rho=zeros(size(a)); ok=v>0;
rho(ok)=min(.98,max(0,num(ok)./v(ok)+1.2/size(z,2)));
p=bsxfun(@power,rho,steps);
w=p+bsxfun(@times,rho.*(.4+.6*rho),1-p);
y=bsxfun(@plus,a,bsxfun(@times,w,z(:,end)-a));
end
