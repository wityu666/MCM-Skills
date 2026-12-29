function r=group_estimates(method,x,varargin)
%GROUP_ESTIMATES Finite stratified totals or competing risks.
% share rows [population, sample, positive]; incidence rows [duration,event].
% Call group_estimates('incidence',x,horizon,K). Events 1..K; 0 = censor.
    narginchk(2,4);
    assert(isa(x,'double') && isreal(x) && ismatrix(x) && all(isfinite(x(:))) && all(x(:)>=0));
    if strcmp(method,'share')
        assert(nargin==2 && size(x,2)==3 && size(x,1)>0 && all(x(:)==fix(x(:))));
        a=x(:,1);b=x(:,2);c=x(:,3);
        assert(sum(a)<flintmax && all(b>=1 & a>=b & b>=c));
        w=a/sum(a);p=c./b;
        v=w.^2.*(1-b./a).*p.*(1-p)./max(b-1,1);
        v(b==1 & a>b)=NaN;
        r=struct('estimate',sum(w.*p),'unweighted',mean(p),'n',sum(b),'total',sum(a),...
            'variance',sum(v),'se',sqrt(sum(v)),'strata',[w p v]);
    elseif strcmp(method,'incidence')
        assert(nargin==4 && size(x,2)==2);
        at=varargin{1};k=varargin{2};
        validateattributes(at,{'double'},{'scalar','finite','real','nonnegative'});
        validateattributes(k,{'double'},{'scalar','integer','real','finite','positive'});
        t=x(:,1);e=x(:,2);assert(all(e==fix(e) & e<=k));
        u=unique(t(t<=at));s=1;p=zeros(1,k);n=numel(t);log=zeros(numel(u),4+2*k);
        for i=1:numel(u)
            codes=e(t==u(i));
            counts=accumarray(codes+1,1,[k+1 1])';
            p=p+s*counts(2:end)/n;
            s=s*(n-sum(counts(2:end)))/n;
            log(i,:)=[u(i) n counts s p];
            n=n-numel(codes);
        end
        assert(abs(sum(p)+s-1)<1e-9);
        status='ESTIMATED';
        if isempty(t) || (at>max(t) && s>0)
            p(:)=NaN;s=NaN;status='UNSUPPORTED';
        end
        r=struct('status',status,'cumulative',p,'survival',s,'n',numel(t),...
            'entering_risk',sum(t>=at),'history',log);
    else
        error('Unknown estimator.');
    end
end
