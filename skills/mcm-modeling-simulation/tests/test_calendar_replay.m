function test_calendar_replay()
    z=calendar_replay(2*ones(3,2),[1 2 0],[0 1 2],[.01 .02],100);
    assert(abs(z.final_cash-100*.99*.98/(1.01*1.02))<1e-12);
    assert(z.legs==4 && abs(z.fees+z.final_cash-100)<1e-12);
    z=calendar_replay([NaN 1;2 1;NaN 10;4 1;NaN 1],[1 1 2 1 0],[0 0 2 2 0],[0 0]);
    assert(z.blocked==3 && z.legs==1 && isempty(z.final_cash) && z.marked==2);
    assert(isequal(z.ledger(:,4),[1;1;1;2;2]));
    bad={@() calendar_replay(1,1,0,1),@() calendar_replay(1,0,1,0),...
        @() calendar_replay(1,2,0,0),@() calendar_replay(0,1,0,.1)};
    for i=1:numel(bad)
        fail=false;
        try
            bad{i}();
        catch e
            fail=strncmp(e.identifier,'calendar_replay:',16);
        end
        assert(fail);
    end
    disp('calendar_replay passed');
end
