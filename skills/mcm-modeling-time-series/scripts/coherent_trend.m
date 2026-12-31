function out=coherent_trend(history,horizon,bounds,delay,pointLimit)
%COHERENT_TREND Damped common slope when both halves and most peers agree.
% Supply released regular years, units in rows. Use one consistent datum.
% Point cap and penalty bounds refer to the last observed value, not truth.
if nargin<4, delay=0; end
if nargin<5, pointLimit=[]; end
if size(history,2)>256
    error('coherent_trend:length','Select a short annual prefix.');
end
base=panel_reversion(history,horizon,bounds,delay,pointLimit);
x=double(history); lo=double(bounds(1)); hi=double(bounds(2));
last=x(:,end); offset=min(x(:)); width=max(x(:))-offset;
if width==0, width=1; end
z=(x-offset)/width;
[a,b,signal]=stability(z);
[~,common,support]=stability(median(bsxfun(@minus,z,mean(z,2)),1));
share=mean(b*common>0);
weight=signal.*(b*common>0).*support*max(0,2*share-1);
weight(abs(b)<=32*eps)=0;
if abs(common)<=32*eps, weight(:)=0; end
elapsed=-10*expm1(-base.steps/10);
trend=offset+width*bsxfun(@plus,a,common*elapsed);
raw=base.path+bsxfun(@times,weight,trend-base.path);
path=max(lo,min(hi,raw));
if ~isempty(pointLimit)
    cap=double(pointLimit);
    path=bsxfun(@plus,last,max(-cap,min(cap,bsxfun(@minus,path,last))));
    path=max(lo,min(hi,path));
end
delta=abs(bsxfun(@minus,path,last));
if any(~isfinite([raw(:);delta(:);mean(delta,2);b*width;common*width]))
    error('coherent_trend:scale','Rescale the physical values.');
end
out=struct('status','SCENARIO','path',path,'reference',base,'common_slope',width*common,...
    'individual_slope',b*width,'direction_share',share,'weight',weight,'damping_years',10,...
    'delay',base.delay,'steps',base.steps,'point_bound',max(delta,[],2),...
    'mae_penalty_bound',mean(delta,2),'terminal_penalty_bound',delta(:,end),...
    'modified',raw~=path,'point_limit',pointLimit);
end

function [a,b,signal]=stability(x)
n=size(x,2); q=floor(n/2); [b,a,noise]=medfit(x);
early=medfit(x(:,1:q)); late=medfit(x(:,end-q+1:end));
aligned=b.*early>0 & b.*late>0;
trend=n*abs(b); total=trend+2*noise;
signal=zeros(size(trend)); ix=total>0 & aligned;
signal(ix)=trend(ix)./total(ix);
end

function [b,a,noise]=medfit(x)
n=size(x,2); [i,j]=find(triu(true(n),1));
slopes=bsxfun(@rdivide,x(:,j)-x(:,i),(j-i)');
b=median(slopes,2);
dev=x-b*((1:n)-n);
a=median(dev,2);
noise=1.4826*median(abs(bsxfun(@minus,dev,a)),2);
end
