function r = merge_queue(a,c,p,b,space,coupling)
%MERGE_QUEUE Two-stage fluid queues. Slots are rows; amounts are per slot.
% Python-equivalent inputs; final movement column denotes direct bypass.
    narginchk(5,6);
    if nargin<6, coupling='common'; end
    for v={a,c,p,b,space}
        validateattributes(v{1},{'double'},{'2d','finite','real','nonnegative','nonempty'});
    end
    assert(isvector(space) && any(strcmp(coupling,{'common','separate'})),'Check storage and throttle rule.');
    space=space(:)';
    [t,n]=size(a);m=numel(space);
    assert(isequal(size(c),[t n]) && isequal(size(p),[n m]) && isequal(size(b),[t m]));
    assert(all(sum(p,2)<=1+1e-12),'Disjoint movement shares required.');
    p=p./max(1,sum(p,2));
    turn=[p max(0,1-sum(p,2))];
    queue=zeros(size(turn));z=zeros(1,m);
    q=zeros(t,n);cross=q;down=b;served=b;used=b;factors=b;
    mov=zeros(t,n,m+1);bypass=zeros(t,1);
    for i=1:t
        queue=queue+a(i,:)'.*turn;
        mass=sum(queue,2);
        ratio=ones(n,1);active=mass>c(i,:)';
        ratio(active)=c(i,active)'./mass(active);
        proposed=queue.*ratio;
        need=sum(proposed(:,1:m),1);
        room=max(0,space-z)+b(i,:);
        mult=ones(1,m+1);active=find(need>room);
        mult(active)=room(active)./need(active);
        factors(i,:)=mult(1:m);
        if strcmp(coupling,'common'),mult(:)=min(mult);end
        admitted=proposed.*mult;
        mov(i,:,:)=reshape(admitted,[1 n m+1]);
        queue=max(0,queue-admitted);
        q(i,:)=sum(queue,2)';
        cross(i,:)=sum(admitted,2)';
        bypass(i)=sum(admitted(:,end));
        used(i,:)=sum(admitted(:,1:m),1);
        z=z+used(i,:);
        served(i,:)=min(z,b(i,:));
        z=z-served(i,:);
        down(i,:)=z;
    end
    inflow=cumsum(sum(a,2));
    released=cumsum(sum(served,2)+bypass);
    pending=sum(q,2)+sum(down,2);
    gap=abs(inflow-released-pending);
    assert(all(isfinite(gap)) && all(gap<=1e-9+1e-10*inflow) && ...
        all(all(down<=space+1e-9+1e-10*inflow)),'Flow balance or storage failure.');
    r=struct('upstream',q,'crossed',cross,'downstream',down,'served',served,...
        'bypass',bypass,'by_movement',mov,'entering',used,'factors',factors,...
        'pending',pending,'exit_cumulative',released,'max_balance_residual',max(gap));
end
