function out=sphere_cover_bound(r,small,large,prices)
%SPHERE_COVER_BOUND A conditional price certificate for radii r and 2r.
% Boxes have 3 lower and 3 upper coordinates. Sites have 3 coordinates
% and one weight. Completeness of the center covers is an external premise.
    narginchk(4,4);
    validateattributes(r,{'double'},{'integer','scalar','positive','finite','real','<=',2048});
    validateattributes(prices,{'double'},{'integer','2d','nonempty','ncols',4,'finite','real'});
    assert(all(all(abs(prices(:,1:3))<=10000)) && all(prices(:,4)>0));
    total=sum(prices(:,4)); scale=2*r*r; num=total*scale*8;
    assert(num<flintmax);
    boxes={small,large}; mins=[NaN NaN];
    m=size(prices,1); block=max(1,floor(400000/m));
    for k=1:2
        b=boxes{k};
        if isequal(size(b),[0 0]),b=zeros(0,6);end
        validateattributes(b,{'double'},{'integer','2d','ncols',6,'finite','real'});
        assert(all(abs(b(:))<=10000) && all(all(b(:,1:3)<=b(:,4:6))));
        if isempty(b),continue;end
        low=Inf;
        for start=1:block:size(b,1)
            x=b(start:min(start+block-1,size(b,1)),:);
            ds=zeros(size(x,1),m);
            for j=1:3
                t=prices(:,j)';
                ds=ds+max(abs(bsxfun(@minus,x(:,j),t)),abs(bsxfun(@minus,x(:,j+3),t))).^2;
            end
            if k==1
                val=max(scale-ds,0);
            else
                val=zeros(size(ds)); ix=ds<4*r*r; d=ds(ix);
                u=ceil(sqrt(d*10000)); assert(all(u.^2>=d*10000));
                one=floor((300*r-u).^2/10000);
                numerator=(7*r*r-d).^2; divisor=2*max(d,1);
                many=floor(numerator./divisor);
                assert(all(many.*divisor<=numerator));
                many(d==0)=scale;
                val(ix)=min(scale,min(one,many));
            end
            low=min(low,min(val*prices(:,4)));
        end
        mins(k)=low;
    end
    den=mins.*[8 1]; den=den(~isnan(den));
    if isempty(den)
        den=num;num=0;
    else
        den=min(den);
    end
    if den==0
        status='NO_BOUND'; cap=NaN;
    else
        status='CONDITIONAL_BOUND'; cap=floor(num/den);
        assert(cap*den<=num && (cap+1)*den>num);
    end
    out=struct('status',status,'cap',cap,'numerator',num,'denominator',den, ...
        'min_prices',mins,'weight_sum',total,'price_scale',scale, ...
        'check_sites',m,'outer_coverage_verified',false);
end
