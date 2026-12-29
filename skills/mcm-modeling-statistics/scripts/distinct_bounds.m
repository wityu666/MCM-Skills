function out=distinct_bounds(n,probs,exact)
%DISTINCT_BOUNDS Moment bounds for independent draws from one finite law.
    narginchk(2,3);
    if nargin<3, exact=false; end
    validateattributes(n,{'double'},{'scalar','integer','real','finite','>=',0,'<=',1e15});
    validateattributes(probs,{'double'},{'real','vector','finite','nonempty','>=',0,'<=',1});
    validateattributes(exact,{'logical'},{'scalar'});
    t=sum(probs); assert(abs(t-1)<=1e-12);
    p=probs(probs>0)/t;
    s2=sum(p.^2); s3=sum(p.^3);
    m=n*(n-1)/2*s2;
    v=m+n*(n-1)*(n-2)*s3+n*(n-1)*(n-2)*(n-3)/4*s2^2;
    hi=min(1,m); lo=0; result=[];
    if v>0, lo=min(hi,m^2/v); end
    if n<=1
        lo=0; hi=0; result=1;
    elseif n>numel(p)
        lo=1; hi=1; result=0;
    elseif exact
        a=zeros(1,n+1); a(1)=1;
        for i=1:numel(p)
            for k=min(i,n):-1:1
                a(k+1)=a(k+1)+k*p(i)*a(k);
            end
        end
        result=min(1,a(end));
    end
    out=struct('size',n,'support',numel(p),'pair',s2,'triple',s3, ...
        'expected_pairs',m,'second_moment',v,'collision',[lo hi], ...
        'distinct',[1-hi 1-lo],'distinct_recursion',result);
end
