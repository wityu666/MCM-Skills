function out=empirical_summary(x,p,b)
%EMPIRICAL_SUMMARY Type 7, optional positive row denominators. Empty -> NaN.
    if nargin<2,p=[.25 .5 .75];end
    assert(isa(x,'double') && isreal(x) && (isempty(x) || isvector(x)) && all(isfinite(x(:))));
    validateattributes(p,{'double'},{'real','finite','vector','nonempty','>=',0,'<=',1});
    x=x(:);
    if nargin>=3
        assert(isa(b,'double') && isreal(b) && (isvector(b) || isempty(b)) && numel(b)==numel(x));
        assert(all(isfinite(b(:))) && all(b(:)>0));
        x=x./b(:);assert(all(isfinite(x)));
    end
    x=sort(x);n=numel(x);q=NaN(numel(p),1);
    if n>0
        j=(n-1)*p(:);i=floor(j);r=j-i;
        q=(1-r).*x(i+1)+r.*x(min(i+2,n));
        assert(all(isfinite(q)));
    end
    out=struct('n',n,'probabilities',p(:),'quantiles',q);
end
