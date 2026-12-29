function test_cutoff_rule
    a=cutoff_rule('select',[8 1;4 1;4 0;1 1],[8 4 1],3,1,3,true);
    assert(a.cutoff==4 && isequal(a.values(:,8),[6;4;1]));
    b=cutoff_rule('check',[9 1;9 0;4 1;5 0;2 1],a.cutoff,3,1,3,true);
    assert(strcmp(b.status,'CAP_EXCEEDED') && b.values(8)==5 && b.values(10)==1);
    z=cutoff_rule('select',[1 0],[1 2 3],1,1,1,false);
    assert(z.cutoff==3 && isnan(z.values(1,6)) && isnan(z.values(1,7)));
    disp('PASS frozen batch threshold');
end
