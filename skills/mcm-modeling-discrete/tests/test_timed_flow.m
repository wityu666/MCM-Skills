function test_timed_flow(backend)
if nargin<1, backend='linprog'; end
arcs={1,2,1,8,1; 2,3,1,2,3};
r=timed_flow(3,arcs,1,3,5,3,backend);
assert(strcmp(r.status,'INFEASIBLE'));
r=timed_flow(3,arcs,1,3,5,4,backend);
assert(abs(r.cost-20)<1e-8);
arcs={1,2,1,[3 0 0],1; 2,3,1,[0 0 3],2};
r=timed_flow(3,arcs,1,3,3,3,backend);
assert(abs(r.inventory(2,2)-3)<1e-8 && abs(r.cost-9)<1e-8);
arcs={1,2,1,2,1;2,3,1,3,1;1,3,1,[1 2],5};
for volume=1:5
    r=timed_flow(3,arcs,1,3,volume,2,backend);
    assert(abs(r.cost-(2*min(volume,2)+5*max(volume-2,0)))<1e-8);
end
r=timed_flow(2,{1,2,1,1,3;1,2,1,2,8},1,2,1.5,1,backend);
assert(abs(r.cost-7)<1e-8);
if strcmp(backend,'glpk'), mip='glpk'; else, mip='intlinprog'; end
r=timed_flow(2,{1,2,1,10,1},1,2,7,1,mip,100,{{4,5,2,false}});
assert(strcmp(r.status,'OPTIMAL_MILP') && abs(r.cost-17)<1e-8 && r.departures(1,5)==2);
r=timed_flow(2,{1,2,1,10,1},1,2,7,1,mip,100,{{4,5,2,true}});
assert(strcmp(r.status,'INFEASIBLE'));
r=timed_flow(3,{1,2,1,4,1;2,3,1,4,1},1,3,3,3,mip,100,{{4,2,[1 0 0],false},{4,2,[0 0 1],false}});
assert(abs(r.cost-10)<1e-8 && abs(r.inventory(2,2)-3)<1e-8);
for d=1:19
    r=timed_flow(2,{1,2,1,9,0;1,2,1,10,0},1,2,d,1,mip,100,{{3,4,3,false},{5,6,2,false}});
    [a,b]=ndgrid(0:3,0:2); cost=4*a+6*b;
    assert(abs(min(cost(3*a+5*b>=d))-r.cost)<1e-8);
end
fprintf('TIMED_FLOW_CASES_OK backend=%s\n',backend);
end
