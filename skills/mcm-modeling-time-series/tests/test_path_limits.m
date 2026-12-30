function test_path_limits
    r=[1 2 5 6; 3 1 5 9];
    a=path_limits([0 2 300 -10],r,[2 1]);
    assert(isequal(a.path,[2 2 6 8]') && isequal(a.penalties.maximum,[2 1]'));
    f=path_limits(zeros(1,4),r,[.5 .5]);
    assert(isequal(f.conflict_leads,[1 4]') && f.minimum_common_increase==1);
    assert(isempty(f.path) && isempty(f.penalties) && strcmp(f.status,'INCOMPATIBLE'));
    v=path_limits(zeros(1,4),r,[1.5 1.5]);
    assert(v.path(end)==7.5 && v.penalties.last_block(1)==mean(abs(v.path-r(1,:)')));
    for i=0:6
        p=mod((1:41)*31+i,104);
        z=mod([1:41;42:82;83:123]*17+i,30)+20;
        b=[17 16 15]; x=path_limits(p,z,b);
        y=path_limits(p(1:7),z(:,1:7),b);
        assert(isequal(x.path(1:7),y.path) && all(x.penalties.maximum<=b'));
    end
    bad={@()path_limits([1 2],r,[1 2]),@()path_limits(1,2,-1), ...
        @()path_limits(1,101,1),@()path_limits(1,NaN,1)};
    for i=1:numel(bad)
        caught=false;
        try
            bad{i}();
        catch
            caught=true;
        end
        assert(caught);
    end
end
