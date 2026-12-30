function test_previous_windows
    prev=[1 1 1 1 1 1 5;1 1 1 1 1 3 8;1 1 1 1 1 9 10];
    test=[prev(1,:);1 2 1 1 1 2 7;1 1 1 1 1 7 11;1 1 1 1 1 8 9; ...
          1 1 1 2 1 1 5;2 3 1 1 1 1 5];
    a=previous_windows(prev,test);
    assert(isequal(a.status_code,(1:6)') && isequal(a.shared_ticks,[4;5;2;0;0;0]));
    assert(a.same_source==5 && a.same_bytes==4 && a.exact==1 && a.shared_fraction==.5);
    assert(strcmp(a.status,'HISTORY_UNVERIFIED'));
    b=previous_windows(prev,zeros(0,7),true);
    assert(strcmp(b.status,'NO_WINDOWS') && isnan(b.shared_fraction));
    z=previous_windows(zeros(0,7),test,true);
    assert(z.shared_fraction==0 && strcmp(z.status,'LEDGER_COMPARED'));
    bad={prev([2 2],:),[1 1 1 1 1 0 0],[2 1 1 1 1 0 1], ...
          [1 2 1 1 2 3 4],[1 2 1 0 1 3 4],[1 2 1 1 1 .5 2]};
    for j=1:numel(bad)
        thrown=false;
        try
            previous_windows(prev,bad{j});
        catch
            thrown=true;
        end
        assert(thrown);
    end
    disp('PASS source reuse, half-open clocks, aliases, revised releases and adjacent slots');
end
