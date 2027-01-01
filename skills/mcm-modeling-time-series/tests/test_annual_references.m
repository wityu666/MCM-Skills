function test_annual_references()
    x=[1.5*(0:24);18*ones(1,25)];
    r=annual_references(x,41,[-9 100],2);f=r.forecasts;
    assert(numel(r.names)==9 && isequal(r.steps,3:43));
    assert(all(f.mean25(1,:)==18) && all(f.mean5(1,:)==33));
    for j=1:9
        y=f.(r.names{j});
        assert(all(abs(y(2,:)-18)<1e-10));
    end
    for name={'line','five_ends','drift'}
        v=f.(name{1});
        assert(all(abs(v(1,:)-min(100,36+1.5*(3:43)))<1e-12));
    end
    for op={@()annual_references(x(:,1:24),1,[0 100]),@()annual_references(x,1,[0 10]), ...
            @()annual_references(x,1,[-1 100],-.5)}
        caught=false;
        try
            op{1}();
        catch
            caught=true;
        end
        assert(caught);
    end
end
