function test_sphere_cover_bound
    b=zeros(1,6);s=[0 0 0 1];e=zeros(0,6);
    for r=[1 10 160 500]
        q=sphere_cover_bound(r,b,e,s); assert(q.cap==1);
        q=sphere_cover_bound(r,b,b,s); assert(q.cap==8 && ~q.outer_coverage_verified);
        q=sphere_cover_bound(r,e,b,[2*r 0 0 1]);assert(isnan(q.cap));
        q=sphere_cover_bound(r,e,e,s);assert(q.cap==0);
        x=[-3*r 0 0;0 0 0;3*r 0 0];boxes=[x x];
        q=sphere_cover_bound(r,boxes([1 3],:),boxes(2,:),[x ones(3,1);r 0 0 3]);
        assert(q.cap>=10);
    end
    bad=false;
    try
        sphere_cover_bound(2,b,e,[0 0 0 -1]);
    catch
        bad=true;
    end
    assert(bad);
end
