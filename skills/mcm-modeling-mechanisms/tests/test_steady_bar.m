function test_steady_bar
    a=steady_bar([1 2 0;2 2 8;1 2 0],0,0);
    assert(a.left_out==8 && a.right_out==8 && isequal(a.maximum,[2 6 0]));
    b=steady_bar([2 1 -8],3,3);
    assert(b.minimum(2)==-1);
    c=steady_bar([2 4 0;1 2 0],40,10);
    assert(c.readings(2,2)==25 && c.left_out==-30);
    disp('PASS steady segment flux');
end
