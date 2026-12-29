function test_single_period
    a=single_period([2 9],1,1);b=single_period([2 9],2,1);
    assert(a.chosen==2 && b.chosen==9);
    c=single_period([2 9],1,1,[0 4 12]);
    assert(c.chosen==4 && c.expected_loss==3.5);
    q=single_period([0 7 10],2,3,[0 7 10],[0 .5 .5]);
    assert(q.chosen==7);
    fprintf('PASS one-period underage and overage comparisons\n');
end
