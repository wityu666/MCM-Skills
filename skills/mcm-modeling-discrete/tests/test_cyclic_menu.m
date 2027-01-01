function test_cyclic_menu()
    v=true(3,2);e=true(3,2,2);e(3,1,1)=false;
    c=[0 6;0 4;0 2];d=cyclic_menu(v,c,e);
    assert(strcmp(d.status,'OPTIMAL') && isequal(d.choice,[1;1;2]));
    assert(d.cost==2 && isequal(d.by_start,[2 6]));
    e(3,:,:)=false;
    d=cyclic_menu(v,c,e);
    assert(strcmp(d.status,'INFEASIBLE') && isempty(d.cost) && all(isnan(d.by_start)));
    z=cyclic_menu(true(2,1),[2;5],true(2,1,1));
    assert(z.cost==7 && all(z.choice==1));
    bad={@()cyclic_menu(v,c+.1,e),@()cyclic_menu(v,-c,e),@()cyclic_menu(v,c,e(1:2,:,:)), ...
         @()cyclic_menu(v,ones(3,2)*2^52,e),@()cyclic_menu(double(v),c,e)};
    for j=1:numel(bad)
        caught=false;
        try
            bad{j}();
        catch
            caught=true;
        end
        assert(caught);
    end
end
