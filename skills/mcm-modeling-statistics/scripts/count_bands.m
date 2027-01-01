function a=count_bands(actual,point,previous,newPoint,newPrevious,alpha,scale,split)
%COUNT_BANDS Separate calibration and issue sets. No time-series coverage guarantee.
% NaN endpoints when the required rank exceeds the available stratum size.
    narginchk(5,8);
    if nargin<6,alpha=.1;end
    if nargin<7,scale='sqrt';end
    if nargin<8,split=[];end
    validateattributes(alpha,{'double'},{'real','finite','scalar','>',0,'<',1});
    assert(ischar(scale) && isrow(scale));
    power=find(strcmp({'absolute','sqrt','relative'},scale))-1;
    assert(isscalar(power));power=power/2;
    x=valid(actual,true,true);p=valid(point,false,true); b=valid(previous,true,true);
    y=valid(newPoint,false,false);u=valid(newPrevious,true,false);
    assert(numel(x)==numel(p) && numel(b)==numel(x) && numel(u)==numel(y));
    if ~isempty(split)
        validateattributes(split,{'numeric'},{'real','finite','positive','scalar','integer','<',2^52});
        old=b>=split;new=u>=split;
    else
        old=false(size(b));new=false(size(u));
    end
    z=abs(x-p)./(1+b).^power;
    q=nan(size(y));rank=q;n=q;
    for high=[false true]
        mask=new==high;
        s=sort(z(old==high));m=numel(s);
        t=floor((m+1)*alpha);
        if (t+1)/(m+1)<=alpha,t=t+1;elseif t/(m+1)>alpha,t=t-1;end
        k=m+1-t;
        rank(mask)=k;n(mask)=m;
        if k<=m,q(mask)=s(k);end
    end
    radius=q.*(1+u).^power;
    lo=max(0,y-radius);lo(isnan(q))=NaN;
    a=struct('status','DIAGNOSTIC','alpha',alpha,'scale',scale,'split',split,...
        'n_calibration',numel(x),'n',n,'rank',rank,'threshold',q,'point',y,...
        'high',new,'lower',lo,'upper',y+radius);
end

function z=valid(x,whole,allowEmpty)
    assert(isnumeric(x) && isreal(x) && ~issparse(x));
    assert((isvector(x) && ~isempty(x)) || (allowEmpty && isempty(x) && ismatrix(x)));
    z=double(x(:));
    assert(all(isfinite(z) & z>=0 & z<2^52));
    if whole,assert(all(z==fix(z)));end
end
