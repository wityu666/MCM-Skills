function r=steady_bar(z,a,b)
%STEADY_BAR Segments [length kA power_per_length]. End temperatures a,b.
% Each reading is [position temperature signed_rightward_flux].
    narginchk(3,3);
    validateattributes(z,{'double'},{'real','finite','nonempty','2d','ncols',3});
    validateattributes(a,{'double'},{'real','finite','scalar'});
    validateattributes(b,{'double'},{'real','finite','scalar'});
    assert(all(z(:,1)>0 & z(:,2)>0));
    dw=z(:,1).*z(:,3);pre=[0;cumsum(dw(1:end-1))];
    resist=z(:,1)./z(:,2);
    q0=(a-b-sum(resist.*(pre+dw/2)))/sum(resist);
    n=size(z,1);
    trace=NaN(1+2*n,3);trace(1,:)=[0 a q0];j=1;
    for i=1:n
        x=trace(j,1);temp=trace(j,2);q=trace(j,3);
        len=z(i,1);ka=z(i,2);s=z(i,3);steps=len;
        if s~=0 && -q/s>0 && -q/s<len
            steps=[-q/s len];
        end
        for h=steps
            j=j+1;
            trace(j,:)=[x+h temp-h*(q+s*h/2)/ka q+s*h];
        end
    end
    trace=trace(1:j,:);out=trace(end,3);power=sum(dw);
    assert(all(isfinite(trace(:))) && isfinite(power));
    assert(abs(trace(end,2)-b)<=1e-9*max([1;abs(trace(:,2));abs(b)]));
    assert(abs(out-q0-power)<=1e-10*max([1 abs(out) abs(q0) abs(power)]));
    [~,high]=max(trace(:,2));[~,low]=min(trace(:,2));
    r=struct('left_out',-q0,'right_out',out,'input_power',power,'readings',trace,...
        'maximum',trace(high,:),'minimum',trace(low,:));
end
