function test_packing_witness()
    p=[1 1 2 2 0];
    a=packing_witness([2 2],p);
    assert(a.feasible && isempty(a.pair_margin));
    a=packing_witness([4 2],[p;p]);
    assert(~a.feasible && a.pair_margin==-2);
    a=packing_witness([4 2],[p;3 1 2 2 0]);
    assert(a.feasible && a.wall_margin==0 && a.pair_margin==0);
    a=packing_witness([4 4],[1 1 2 2 .25;2.9 2.9 2 2 .25]);
    assert(a.feasible && abs(a.pair_margin-(sqrt(2)*.4-.5))<1e-12);
    a=packing_witness([6 2],[1 1 2 2 1;3 1 2 2 0;4.9 1 2 2 .5]);
    assert(~a.feasible && isequal(a.limiting_pair,[2 3]));
    a=packing_witness([6 2],zeros(0,5));
    assert(a.feasible && isempty(a.wall_margin));
    failed=false;
    try
        packing_witness([4 4],[1 1 2 2 1.1]);
    catch e
        failed=strcmp(e.identifier,'packing_witness:shape');
    end
    assert(failed);
    disp('packing_witness passed');
end
