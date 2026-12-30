function test_corridor_flow
    cells=[1 2 .5 0;1 2 0 0];e=zeros(40,2);e(1,1)=2;
    q=corridor_flow(cells,e,60,.5);
    assert(abs(q.mean_headway-1.6)<1e-12 && sum(q.exits(:))==2);
    assert(q.average_delay_minutes==0 && strcmp(q.status,'DRAINED'));
    assert(isequal(q.resident(1:4,:),[0 0;2 0;0 1;0 0]));
    a=corridor_flow(cells,[2 0],60,.5);
    assert(isnan(a.average_delay_minutes) && a.remaining==2);
    e=zeros(400,2);e(1:25,1)=100;e(1:12,2)=18;
    p=corridor_flow([1 3 .95 0;1 1 0 .1],e,60,.5,1,[1.8,1],[],[60,15],120);
    assert(any(p.backpressure(:)) && abs(sum(p.exits(:))-sum(e(:)))<1e-6);
    assert(p.max_balance_error<1e-8 && p.average_delay_minutes>0);
    bad=false;
    try
        corridor_flow(cells,e,61,.5);
    catch
        bad=true;
    end
    assert(bad);
end
