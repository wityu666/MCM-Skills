function r=fluid_wait(rows,threshold)
%FLUID_WAIT Initially empty, work-conserving fluid queue. Strict threshold.
% Rows [duration arrival_start arrival_end service]. Times begin at zero.
    narginchk(1,2);
    if nargin==1,threshold=0;end
    validateattributes(rows,{'double'},{'nonempty','real','finite','nonnegative','ncols',4,'2d'});
    validateattributes(threshold,{'double'},{'scalar','real','finite','nonnegative'});
    assert(all(rows(:,1)>0));
    t=0;q=0;area=0;peak=0;when=0;last=NaN;total=0;
    n=size(rows,1);intervals=zeros(2*n,2);k=0;
    for i=1:n
        d=rows(i,1);a=rows(i,2);b=rows(i,3);c=rows(i,4);
        total=total+d*(a+b)/2;g=(b-a)/d;
        x=[0 d];
        if min(a,b)<c && c<max(a,b),x=[0 (c-a)/(b-a)*d d];end
        for j=1:numel(x)-1
            u=x(j);len=x(j+1)-u;v=(a-c)+g*u;
            z=q+len*(v+g*len/2);
            assert(isfinite(z) && len>0);
            busy=len;
            if z<0,busy=root(q,v,g,len,0,z);end
            tail=max(0,z);
            if q>0 && tail==0,last=t+busy;end
            if tail>peak,peak=tail;when=t+len;end
            if q>threshold || tail>threshold
                start=t;stop=t+len;
                if q<=threshold,start=t+root(q,v,g,len,threshold,z);end
                if tail<=threshold,stop=t+root(q,v,g,len,threshold,z);end
                if q>threshold && k>0 && intervals(k,2)==t
                    intervals(k,2)=stop;
                else
                    k=k+1;intervals(k,:)=[start stop];
                end
            end
            inc=q*busy+v*busy^2/2+g*busy^3/6;
            assert(isfinite(inc) && inc>=-1e-12*max(1,total*len));
            area=area+max(0,inc);t=t+len;q=tail;
        end
    end
    assert(all(isfinite([t area total])));
    avg=NaN;
    if total>0 && q==0,avg=area/total;end
    if q>0,last=NaN;end
    intervals=intervals(1:k,:);
    r=struct('peak',peak,'peak_time',when,'arrivals',total,'area',area,...
        'pending',q,'mean_wait',avg,'last_clear',last,'above',intervals,...
        'longest',max([0;intervals(:,2)-intervals(:,1)]));
end
function h=root(q,v,g,len,cut,z)
    if q==cut,h=0;return;end
    if z==cut,h=len;return;end
    lo=0;hi=len;
    for k=1:64
        m=(lo+hi)/2;
        if ((q+m*(v+g*m/2))<cut)==(z>q)
            lo=m;
        else
            hi=m;
        end
    end
    h=(lo+hi)/2;
end
