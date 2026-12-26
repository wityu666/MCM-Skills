function test_local_menu()
    ok = logical([1 1 1;1 0 1;0 0 0;1 0 1]);
    r = local_menu([4 4 2;-6 NaN -4;7 8 9;3 5 1],ok,true,[0 1 2 4]);
    assert(isequal(r.choice,[1;3;0;1]));
    assert(isequal(r.ties,[2;1;0;1]));
    assert(isequal(r.feasible,[3;2;0;2]));
    assert(isequaln(r.value,[4;-4;NaN;3]));
    scores = [4 8 9;3 -3 5;-2 -3 4];
    for k=1:48
        mask = reshape(logical(bitget(k,1:9)),3,3);
        mask(:,1) = true;
        x = local_menu(scores,mask,true);
        best = -Inf;
        count = 0;
        for a=1:3
            for b=1:3
                for c=1:3
                    if mask(1,a) && mask(2,b) && mask(3,c)
                        v = scores(1,a)+scores(2,b)+scores(3,c);
                        if v>best
                            best = v;
                            count = 1;
                        elseif v==best
                            count = count+1;
                        end
                    end
                end
            end
        end
        assert(sum(x.value)==best && prod(x.ties)==count);
    end
    cases = {{[0 5;0 9],true(2),false}, {7,1,true}, {1,true,true,2}, ...
        {1,true,true,-1}, {NaN,true,true}, {Inf,false,true}, {1,true,1}, ...
        {[0 1],true,true}, {1,true,true,0.5}, {1,true,true,[1 2]}};
    for i=1:numel(cases)
        bad = false;
        try
            local_menu(cases{i}{:});
        catch
            bad = true;
        end
        assert(bad);
    end
    disp('PASS independent menu, ties, missing choices and coupling refusal');
end
