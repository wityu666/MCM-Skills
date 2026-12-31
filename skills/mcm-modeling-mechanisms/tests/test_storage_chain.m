function test_storage_chain()
q=[0,1,5]; s=[0,2,10]; z=[-3,-2,2]; v=[3;0;0;0];
r=storage_chain(q,s,z,v,ones(4,1));
assert(max(abs(r.outflow-[0;1;2/3;4/9;8/27]))<1e-13);
assert(max(abs(r.residual))<1e-13 && max(abs(r.local_residual))<1e-13);
b=storage_chain(q,s,z,v,ones(4,1),[0 1 5],0);
assert(abs(b.outflow(2)-.75)<1e-13);
c=storage_chain(q,s,z,0,1,[0 2 10],4,0,3);
assert(c.outflow(end)>0 && c.side_storage(end)<3 && abs(c.residual)<1e-13);
f=storage_chain(q,[s;3*s],[z;z],[v,v*.5],[1;2;.2;.5],[s;s],[1,3]);
assert(max(abs(f.residual))<1e-12 && max(abs(f.local_residual(:)))<1e-12);
err=1;
for n=[10,20,40,80]
    a=storage_chain(q,s,z,ones(n,1),ones(n,1)*2/n);
    next=abs(1-exp(-1)-a.outflow(end));
    assert(next<err); err=next;
end
ok=false;
try
    storage_chain(q,s,z,300,1);
catch
    ok=true;
end
assert(ok);
end
