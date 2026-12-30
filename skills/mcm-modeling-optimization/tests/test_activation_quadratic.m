function test_activation_quadratic
r=[5 4 0 1;5 4 0 1];
v=activation_quadratic(r,4);
assert(isequal(v.flows,[2;2]) && v.cost==16 && v.mask==3 && v.subsets==3);
w=activation_quadratic(r,2);
assert(w.mask==1 && w.cost==8 && w.gap==0);
w=activation_quadratic([1 0 0 1;6 0 0 1],5);
assert(isequal(w.flows,[1;4]) && w.cost==17);
w=activation_quadratic(r,11);
assert(strcmp(w.status,'INFEASIBLE') && isempty(w.cost) && isempty(w.flows));
w=activation_quadratic(r,0);
assert(w.mask==0 && w.gap==0);
for i=1:12
    for d=1:10
        t=[7 1 2 i; 5 1 1 3]; w=activation_quadratic(t,d);
        lo=max(0,d-5); hi=min(7,d);
        x=max(lo,min(hi,(6*d-1)/(2*i+6)));
        v=[lo,x,hi]; z=d-v;
        r0=(v>0)+(z>0)+2*v+i*v.^2+z+3*z.^2;
        assert(abs(w.cost-min(r0))<1e-8 && w.gap<1e-8);
    end
end
for a={true,NaN,1.1,[],Inf,[1 2],-1}
    failed=false;
    try
        activation_quadratic(r,a{1});
    catch err
        failed=strcmp(err.identifier,'activation_quadratic:input');
    end
    assert(failed);
end
end
