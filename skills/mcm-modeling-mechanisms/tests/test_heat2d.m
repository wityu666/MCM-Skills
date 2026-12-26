function test_heat2d()
    x=[0 0;1 0;0 1;1 1];
    f=[1 2 4;1 3 4];
    a=heat2d(x,f,0,1,1,2,1,0.005,40,0,0,13);
    assert(max(abs(a.energy(:,3)))<1e-12);
    assert(abs(sum(a.areas)-1)<1e-12 && sum(a.rim_weights)==4);
    assert(isequal(size(a.temperature),[5 4]) && abs(a.time(end)-.2)<1e-14);
    b=heat2d(x,fliplr(f),0,1,1,2,1,0.005,40);
    assert(max(abs(b.temperature(end,:)-a.temperature(end,:)))<1e-12);
    b=heat2d(x,f,0,.1,2,0,1,.2,5,0,3);
    assert(max(abs(b.temperature(end,:)-1.5))<1e-12);
    b=heat2d(x,f,[0;1;2;3],.1,2,0,1,.2,5);
    assert(abs(diff(b.temperature*b.areas))<1e-12);
    b=heat2d(x,f,1,.1,2,0,0,.2,5,2,0);
    assert(max(abs(b.temperature(end,:)-1/1.2^5))<1e-12);
    b=heat2d(x,f,0,1,1,2*ones(4,1),1,.005,40);
    assert(max(abs(a.temperature(end,:)-b.temperature(end,:)))<1e-12);
    h=[.5;5;.5;5];
    z=heat2d(x,f,0,1,1,h,1,.005,40,0,0,1);
    u=.4*z.temperature(8,:)+.6*z.temperature(9,:);
    e=heat2d(x,f,0,1,1,h,1,.005,40,0,0,40,[2 u(2)]);
    assert(max(abs(e.energy(:,3)))<1e-12);
    assert(abs(e.crossing.time-.038)<1e-12 && max(abs(e.crossing.temperature'-u))<1e-12);
    assert(isequal(e.crossing.bracket,[7 8]));
    bad={@() heat2d(x,f,0,1,1,[-2;2;2;2],1,.005,40),...
         @() heat2d(x,f,0,1,1,2,1,.005,40,0,0,40,[0 .4]),...
         @() heat2d(x,[f; f(1,:)],0,1,1,1,1,1,1), ...
         @() heat2d(x,f,NaN,1,1,1,1,1,1),@() heat2d(x,f,0,1,-1,1,1,1,1), ...
         @() heat2d(x,f,0,1,1,1,1,1,0),@() heat2d(x,f,0,1,1,1,1,1,true)};
    for j=1:numel(bad)
        failed=false;
        try
            bad{j}();
        catch e
            failed=strncmp(e.identifier,'heat2d:',7);
        end
        assert(failed);
    end
    disp('heat2d passed');
end
