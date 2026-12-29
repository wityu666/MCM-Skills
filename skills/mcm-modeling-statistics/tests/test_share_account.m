function test_share_account
    x=share_account([1 9 10;2 1 10],[2 19 100;1 1 1],true);
    assert(x.within>0 && x.mix<0 && x.change<0 && abs(x.after-20/101)<1e-10);
    y=share_account([1 0 10],[1 10 10],true);
    assert(y.change==1 && y.mix==0);
    failed=false;
    try
        share_account([1 0 10],[2 1 2],true);
    catch
        failed=true;
    end
    assert(failed);
    fprintf('PASS rate accounting with reordered components\n');
end
