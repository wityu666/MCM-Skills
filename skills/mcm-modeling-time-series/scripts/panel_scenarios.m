function out=panel_scenarios(history,horizon,bounds,delay,pointLimit,memory)
%PANEL_SCENARIOS Candidate only. Calibrate and validate outside this function.
% Rows are comparable units, columns are released, equally spaced years.
if nargin<4, delay=0; end
if nargin<5, pointLimit=[]; end
if nargin<6, memory=50; end
validateattributes(memory,{'double'},{'scalar','real','finite'});
if ~ismember(memory,[15,50]) || size(history,2)>256
    error('panel_scenarios:setup','Check damping and prefix length.');
end
prior=panel_reversion(history,horizon,bounds,delay,pointLimit);
y=double(history); lo=double(bounds(1)); hi=double(bounds(2));
[n,m]=size(y); last=y(:,end); offset=min(y(:)); width=max(y(:))-offset;
if width==0, width=1; end
x=(y-offset)/width; base=(prior.path-offset)/width;
clip=@(s) min(1,max(0,s));
center=bsxfun(@minus,x,mean(x,2));
common=robust(median(center,1));
[b,a,noise]=robust(x); b(abs(b)<=32*eps)=0;
if abs(common)<=32*eps, common=0; end
q=floor(m/3); early=median(x(:,1:q),2); middle=median(x(:,q+1:end-q),2);
late=median(x(:,end-q+1:end),2);
sustained=(middle-early).*b>0 & (late-middle).*b>0;
aligned=b*common>0; rise=abs(b)*(m-1);
clarity=ratio(rise,rise+2*noise); support=ratio(rise,rise+noise);
shared=mean(aligned.*clarity); fraction=mean(aligned & sustained);
scale=clip((shared-.6)/.12)*min(1,n/16)*clip((fraction-.65)/.25);
rho=clip(ratio(sum(center(:,1:end-1).*center(:,2:end),2),sum(center(:,1:end-1).^2,2)));
flats=mean(diff(x,1,2)==0,2); continuous=clip(1-2*flats);
persistence=clip((rho-.6)/.3);
here=persistence.*x(:,end)+(1-persistence).*mean(x(:,end-4:end),2);
shrink=.75*continuous.*(.7+.3*clip((.96-rho)/.2));
pull=bsxfun(@plus,here,bsxfun(@times,shrink,bsxfun(@minus,base,here)));
weak=.25*support.*continuous.*(1-persistence).*sustained;
strong=.25*double(aligned); strong(aligned & sustained)=support(aligned & sustained);
weight=max(weak,scale*strong);
idx=(0:m-1)-.5*(m-1); gradient=sum(bsxfun(@times,x,idx),2)/(idx*idx');
endpoint=mean(x,2)+gradient*.5*(m-1);
damping=-memory*expm1(-prior.steps/memory);
straight=bsxfun(@plus,.5*(a+endpoint),.5*(b+gradient)*damping);
raw=offset+width*(pull+bsxfun(@times,weight,straight-pull));
path=max(lo,min(hi,raw));
if ~isempty(pointLimit)
    cap=double(pointLimit);
    path=bsxfun(@plus,last,max(-cap,min(cap,bsxfun(@minus,path,last))));
end
path=max(lo,min(hi,path));
frozen=all(bsxfun(@eq,y,last),2);
h=prior.horizon; path(frozen,:)=repmat(last(frozen),1,h);
delta=abs(bsxfun(@minus,path,last));
if any(~isfinite([raw(:);delta(:);mean(delta,2);b*width;gradient*width]))
    error('panel_scenarios:scale','Rescale inputs.');
end
menu=struct('last',repmat(last,1,h),'reversion',prior.path);
recent=max(lo,min(hi,offset+width*mean(x(:,end-4:end),2)));
prefix=max(lo,min(hi,offset+width*mean(x,2)));
recent(frozen)=last(frozen);prefix(frozen)=last(frozen);
menu.recent=repmat(recent,1,h);menu.prefix=repmat(prefix,1,h);
out=struct('status','SCENARIO','path',path,'baselines',menu,'memory',memory,...
    'delay',prior.delay,'steps',prior.steps,'point_limit',pointLimit,'clipped',raw<lo|raw>hi,...
    'point_bound',max(delta,[],2),'mae_penalty_bound',mean(delta,2),...
    'tail_penalty_bound',mean(delta(:,max(1,h-4):end),2),'terminal_penalty_bound',delta(:,end),...
    'persistence',rho,'flat_fraction',flats,'shared_signal',shared,'sustained_fraction',fraction,...
    'pooling_weight',shrink,'trend_weight',weight,'common_weight',scale,...
    'median_slope',b*width,'linear_slope',gradient*width);
end
function [b,a,noise]=robust(x)
n=size(x,2); [i,j]=find(triu(true(n),1));
b=median(bsxfun(@rdivide,x(:,j)-x(:,i),(j-i)'),2);
dev=x-b*((1:n)-n); a=median(dev,2);
noise=1.4826*median(abs(bsxfun(@minus,dev,a)),2);
end
function v=ratio(a,b)
v=zeros(size(a)); ix=b>0; v(ix)=a(ix)./b(ix);
end
