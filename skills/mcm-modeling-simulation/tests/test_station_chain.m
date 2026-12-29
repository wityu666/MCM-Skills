function test_station_chain
    r=station_chain(1200,[4 3],[600 1440]);
    assert(abs(r.total*3600-9.08832766655)<1e-8);
    for c=[1 2 3 10]
        for u=[0 .5 .99]
            a=u*c; w=a.^(0:c)./factorial(0:c);
            busy=w(end)/(1-u); expected=busy/(sum(w(1:end-1))+busy);
            s=station_chain(a,c,1);
            t=station_chain(a,c,1,false);
            assert(abs(s.wait_probability-expected)<1e-11);
            assert(abs(t.total-1/(1-u))<1e-9 && t.total+1e-10>=s.total);
        end
    end
    b=station_chain(3,[2 3],[2 1]);
    assert(isempty(b.total) && strcmp(b.status,'UNSTABLE'));
    bad=false;
    try
        station_chain(0,[0 3],[1 2]);
    catch
        bad=true;
    end
    assert(bad);
end
