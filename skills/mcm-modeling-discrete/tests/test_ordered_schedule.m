function test_ordered_schedule()
    a=[1 0;1 1];
    r=ordered_schedule(a,[0 0],3);
    assert(isequal(r.schedule,[1 1;1 2;2 1;2 2;3 1;3 2]));
    r=ordered_schedule(a,[0 0],3,true(1,2),[2 2]);
    assert(r.added==2 && r.count==3 && isequal(r.schedule,[2 2;3 1;3 2]));
    r=ordered_schedule(a,[2 2],2);
    assert(r.count==0);
    r=ordered_schedule(a,[0 0],3,logical([1 0;0 1]));
    assert(r.count==6);
    r=ordered_schedule(inf,1,3);
    assert(r.count==1);
    bad={@() ordered_schedule([1 0;0 1],[1 1],3), ...
        @() ordered_schedule(-1,1,3),@() ordered_schedule(1,1,3,true,[3 1]), ...
        @() ordered_schedule(1,1,3,[1;0]),@() ordered_schedule(1,.3,4)};
    for i=1:numel(bad)
        failed=false;
        try
            bad{i}();
        catch e
            failed=strncmp(e.identifier,'ordered_schedule:',17);
        end
        assert(failed);
    end
    disp('ordered_schedule passed');
end
