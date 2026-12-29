function test_lag_comparison
    y=[6,3,NaN,0,0,8,2];
    a=lag_comparison(y,[1,3],3:6);
    assert(a.n==2 && a.zero_count==1 && isequal(a.mae,[3 2.5]) && isequal(a.wape,[3 2.5]));
    assert(isequal(a.scored,[false;true;false;true]));
    b=lag_comparison(y,[1,3],3:6,[0,4,NaN,3,4,5,8]);
    assert(b.n==0 && all(isnan(b.mae)) && b.reason(2,2)==3);
    b=lag_comparison([1,0,0],1,[1 2]);
    assert(isnan(b.wape) && b.mae==.5);
    a=lag_comparison([1;2;3],[2 1],2);
    assert(isequal(a.mae,[2 1]));
    disp('PASS paired one-step errors');
end
