function out = timed_flow(n, arcs, source, sink, demand, H, backend, budget, dispatch)
% Single commodity. Nodes and arc IDs are ONE-based, periods start at ZERO.
% arcs = {from, to, delay, capacity_or_row_calendar, unit_cost; ...}.
% Optional dispatch is one cell per arc, each [] or {payload,fee,limit,full}.
% Select "intlinprog" for integer trips in MATLAB or explicitly "glpk" in Octave.
if nargin<7, backend='linprog'; end
if nargin<8, budget=200000; end
if nargin<9, dispatch=cell(size(arcs,1),1); end
validateattributes(n,{'numeric'},{'scalar','real','integer','finite','>=',2});
validateattributes(source,{'numeric'},{'scalar','real','integer','finite','>=',1,'<=',n});
validateattributes(sink,{'numeric'},{'scalar','real','integer','finite','>=',1,'<=',n});
validateattributes(H,{'numeric'},{'scalar','real','integer','positive','finite'});
validateattributes(demand,{'numeric'},{'scalar','real','positive','finite'});
validateattributes(budget,{'numeric'},{'scalar','real','positive','finite','integer'});
n=double(n); source=double(source); sink=double(sink); H=double(H);
demand=double(demand); budget=double(budget);
if source==sink || ~iscell(arcs) || size(arcs,2)~=5 || n*H>budget || ~iscell(dispatch) || numel(dispatch)~=size(arcs,1)
    error('timed_flow:input','Check arc table, endpoints or expansion budget.');
end
edges=zeros(min(budget,(n+size(arcs,1))*H),6); m=0;
trips=zeros(min(budget,size(arcs,1)*H),5); nv=0;
for i=1:size(arcs,1)
    for k=1:2
        validateattributes(arcs{i,k},{'numeric'},{'scalar','real','finite','integer','>=',1,'<=',n});
    end
    validateattributes(arcs{i,3},{'numeric'},{'scalar','real','finite','integer','positive'});
    validateattributes(arcs{i,4},{'numeric'},{'vector','real','finite','nonnegative'});
    validateattributes(arcs{i,5},{'numeric'},{'scalar','real','finite','nonnegative'});
    u=double(arcs{i,1}); v=double(arcs{i,2}); d=double(arcs{i,3});
    cap=double(arcs{i,4}); cost=double(arcs{i,5});
    if isscalar(cap), cap=repmat(cap,1,H); end
    if numel(cap)~=H || u==v, error('timed_flow:arc','Check calendar and vertices.'); end
    veh=dispatch{i};
    if ~isempty(veh)
        if ~iscell(veh) || numel(veh)~=4, error('timed_flow:vehicle','Invalid dispatch rule.'); end
        validateattributes(veh{1},{'numeric'},{'real','finite','positive','scalar'});
        validateattributes(veh{2},{'numeric'},{'real','finite','nonnegative','scalar'});
        validateattributes(veh{3},{'numeric'},{'real','finite','vector','nonnegative','integer','<',2^53});
        validateattributes(veh{4},{'logical'},{'scalar'});
        lim=double(veh{3});
        if isscalar(lim), lim=repmat(lim,1,H); end
        if numel(lim)~=H, error('timed_flow:calendar','Invalid trip calendar.'); end
    end
    for t=0:(H-d)
        if cap(t+1)==0, continue; end
        if ~isempty(veh)
            if lim(t+1)==0, continue; end
            nv=nv+1;
            if nv+m+n*H+1>budget, error('timed_flow:budget','Time expansion too large.'); end
            trips(nv,:)=[m+1,double(veh{1}),double(veh{2}),lim(t+1),double(veh{4})];
        end
        m=m+1;
        if m+nv+n*H>budget, error('timed_flow:budget','Time expansion too large.'); end
        edges(m,:)=[u+n*t,v+n*(t+d),cap(t+1),cost,i,t];
    end
end
shipmentCount=m;
for t=0:H-1
    for u=1:n
        m=m+1;
        edges(m,:)=[u+n*t,u+n*(t+1),demand,0,0,t];
    end
end
edges=edges(1:m,:);
A=sparse([edges(:,1);edges(:,2)],repmat((1:m)',2,1),[ones(m,1);-ones(m,1)],n*(H+1),m);
b=zeros(n*(H+1),1); b(source)=1; b(sink+n*H)=-1;
ub=min(edges(:,3),demand)/demand; lb=zeros(m,1);
c=edges(:,4); trips=trips(1:nv,:);
costs=[c;trips(:,3)/demand]; scale=max(costs); if scale==0, scale=1; end
if any(~isfinite(costs)) || any(~isfinite(trips(:,2)/demand)) || any(trips(:,2)/demand<=0)
    error('timed_flow:range','Rescale fees and payload.');
end
uppers=[ub;trips(:,4)]; lowers=[lb;zeros(nv,1)];
links=sparse([(1:nv)';(1:nv)'],[trips(:,1);m+(1:nv)'],[ones(nv,1);-trips(:,2)/demand],nv,m+nv);
fullLoads=logical(trips(:,5));
E=[A,sparse(numel(b),nv);links(fullLoads,:)];
rhs=[b;zeros(sum(fullLoads),1)]; F=links(~fullLoads,:);
if strcmp(backend,'linprog') && nv==0
    [sol,~,flag]=linprog(costs/scale,[],[],E,rhs,lowers,uppers,optimoptions('linprog','Display','none'));
    infeasible=flag==-2; solved=flag==1;
elseif strcmp(backend,'intlinprog') && nv>0
    [sol,~,flag]=intlinprog(costs/scale,m+(1:nv),F,zeros(size(F,1),1),E,rhs,lowers,uppers, ...
                           optimoptions('intlinprog','Display','off','RelativeGapTolerance',0));
    infeasible=flag==-2; solved=flag==1;
elseif strcmp(backend,'glpk')
    types=[repmat('S',1,numel(rhs)),repmat('U',1,size(F,1))];
    vars=[repmat('C',1,m),repmat('I',1,nv)];
    [sol,~,err,extra]=glpk(costs/scale,[E;F],[rhs;zeros(size(F,1),1)],lowers,uppers,types,vars,1,struct('msglev',0));
    infeasible=(err==10 || (err==0 && extra.status==4));
    solved=err==0 && extra.status==5;
else
    error('timed_flow:backend','Use linprog for continuous flow, intlinprog for trip counts, or glpk.');
end
if infeasible
    out=struct('status','INFEASIBLE','cost',[],'departures',[],'inventory',[],'backend',backend);
    return;
end
if ~solved, error('timed_flow:solver','Transport problem not solved.'); end
x=sol(1:m);
residual=max(abs(A*x-b));
if any(~isfinite(x)) || residual>1e-8 || any(x < -1e-10) || any(x-ub>1e-10)
    error('timed_flow:balance','Check LP tolerances and input scale.');
end
flow=demand*x;
counts=round(sol(m+1:end));
if any(~isfinite(counts)) || any(abs(sol(m+1:end)-counts)>1e-7) || any(counts<0) || any(counts>trips(:,4))
    error('timed_flow:trips','Check integer trip counts.');
end
loads=flow(trips(:,1));
excess=loads-trips(:,2).*counts;
if any(excess>1e-8*demand) || any(abs(excess(fullLoads))>1e-8*demand)
    error('timed_flow:payload','Invalid payload.');
end
free=trips(:,3)==0 & ~fullLoads;
counts(free)=min(counts(free),ceil(max(0,loads(free))./trips(free,2)));
tripsUsed=NaN(shipmentCount,1); tripsUsed(trips(:,1))=counts;
idx=find(flow(1:shipmentCount)>0 | tripsUsed>0);
departures=[edges(idx,5:6),floor((edges(idx,2)-1)/n),flow(idx),tripsUsed(idx)];
tripCost=trips(:,3)'*counts;
total=c'*flow+tripCost;
if ~isfinite(total), error('timed_flow:range','Rescale costs.'); end
status='OPTIMAL_LP'; if nv>0, status='OPTIMAL_MILP'; end
out=struct('status',status,'cost',total,'trip_cost',tripCost,'departures',departures, ...
           'inventory',reshape(flow(shipmentCount+1:end),n,H).','backend',backend, ...
           'max_relative_balance_error',residual);
end
