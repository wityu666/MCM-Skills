function out=corridor_flow(sections,entries,seconds,share,link,headways,pair,speeds,jam)
%CORRIDOR_FLOW Finite-storage cells in one direction and lane group.
% Entry columns are counts per step, not hourly rates.
    narginchk(4,9);
    if nargin<5, link=1; end
    if nargin<6, headways=[1.8,1]; end
    if nargin<7 || isempty(pair), pair=share^2; end
    if nargin<8, speeds=[60,30]; end
    if nargin<9, jam=180; end
    validateattributes(sections,{'double'},{'nonempty','real','finite','2d','ncols',4});
    validateattributes(entries,{'double'},{'nonempty','real','finite','2d','ncols',size(sections,1),'nonnegative'});
    for x={share,link,pair}
        validateattributes(x{1},{'double'},{'real','finite','scalar','>=',0,'<=',1});
    end
    for x={seconds,jam}
        validateattributes(x{1},{'double'},{'real','finite','scalar','positive'});
    end
    for x={headways,speeds}
        validateattributes(x{1},{'double'},{'real','finite','positive','vector','numel',2});
    end
    len=sections(:,1)'; n=sections(:,2)'; b=sections(:,3)'; loss=sections(:,4)';
    assert(all(len>0) && all(n>=1 & n==floor(n)) && all(b>=0 & b<=1) && b(end)==0);
    assert(all(loss>=0 & loss<1) && max(0,2*share-1)<=pair && pair<=share);
    dt=seconds/3600; v=speeds(1); w=speeds(2);
    assert(dt>0 && dt*max(v,w)<=min(len));
    h=headways(1)*(1-link*pair)+headways(2)*link*pair;
    cap=3600*n.*(1-loss)/h; storage=len.*n*jam;
    lineLimit=n*jam*(v/(v+w))*w;
    assert(h>0 && isfinite(h) && all(isfinite([cap,storage,lineLimit])) && all([cap,storage,lineLimit]>0));
    [steps,cols]=size(entries); stock=zeros(steps+1,cols); queue=stock;
    dep=zeros(steps,cols); released=dep; blocked=false(steps,cols);
    for i=1:steps
        outside=queue(i,:)+entries(i,:);
        send=min(cap,v*stock(i,:)./len)*dt;
        upstream=[0,send(1:end-1).*b(1:end-1)];
        supply=min(cap,w*max(storage-stock(i,:),0)./len)*dt;
        request=outside+upstream;
        eta=ones(1,cols); busy=request>0;
        eta(busy)=min(1,supply(busy)./request(busy));
        released(i,:)=outside.*eta;
        dep(i,:)=send.*[eta(2:end),1];
        queue(i+1,:)=outside-released(i,:);
        stock(i+1,:)=stock(i,:)+request.*eta-dep(i,:);
        blocked(i,:)=(upstream>0)&(eta<1-1e-10)&(supply<cap*dt-1e-10);
    end
    exits=bsxfun(@times,dep,1-b);
    residual=cumsum(sum(entries-exits,2))-sum(stock(2:end,:)+queue(2:end,:),2);
    entered=sum(entries(:)); tol=1e-9*max(1,entered);
    assert(isfinite(entered) && all(abs(residual)<=tol));
    assert(all(stock(:)>=-tol) && all(queue(:)>=-tol) && all(max(stock,[],1)<=storage+tol));
    remaining=sum(stock(end,:)+queue(end,:)); status='UNFINISHED';
    wait=sum(sum(queue(1:end-1,:)))*dt; travel=sum(sum(stock(1:end-1,:)))*dt;
    delay=NaN;
    if remaining<=tol
        status='DRAINED';
        if entered>0
            free=sum(sum(dep,1).*len)/v;
            delay=(travel+wait-free)*60/entered;
        end
    end
    out=struct('status',status,'mean_headway',h,'capacity',cap, ...
        'fundamental_limit',min(cap,lineLimit),'remaining',remaining, ...
        'departures',dep,'admissions',released,'exits',exits,'resident',stock, ...
        'queues',queue,'backpressure',blocked,'max_balance_error',max(abs(residual)), ...
        'external_vehicle_hours',wait,'road_vehicle_hours',travel,'average_delay_minutes',delay);
end
