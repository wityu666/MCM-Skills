function out=periodic_check(tile,offsets)
%PERIODIC_CHECK Test supplied integer shifts on every residue, including seams.
% Row and column indices in first are one-based. Does not prove optimality.
validateattributes(tile,{'numeric'},{'real','integer','finite','positive','nonempty','2d','<',2^50});
validateattributes(offsets,{'numeric'},{'real','integer','finite','nonempty','2d','ncols',3,'>',-2^50,'<',2^50});
if any(offsets(:,3)<0 | all(offsets(:,1:2)==0,2))
    error('periodic_check:offset','Use a nonzero displacement and a nonnegative gap.');
end
t=double(tile);d=double(offsets);[m,n]=size(t);bad=0;first=[];
for i=1:m
    for j=1:n
        for k=1:size(d,1)
            a=mod(i-1+d(k,1),m)+1;b=mod(j-1+d(k,2),n)+1;
            gap=abs(t(i,j)-t(a,b));
            if gap<d(k,3)
                bad=bad+1;
                if isempty(first), first=[i,j,d(k,:),gap]; end
            end
        end
    end
end
out=struct('valid',bad==0,'checked',numel(t)*size(d,1),'violations',bad,'first',first,...
    'maximum',max(t(:)),'used',numel(unique(t)));
end
