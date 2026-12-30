function test_annual_blend
    for n=[1 4 8 9 10 20 30 33]
        for c={ones(1,n)*7,mod(1:n,3)*30,mod((1:n)*23,97),1:n}
            x=c{1}; k=[];
            if n>3, k=3; end
            a=annual_blend(x,41,[0 100],k); b=annual_blend(x',5,[0 100],k);
            assert(max(abs(a.path(1:5)-b.path))<1e-10);
            assert(isequal(a.weights,b.weights) && abs(sum(a.weights)-1)<1e-11);
            assert(all(a.validation(:,3)<n));
            assert(all(a.path>=0 & a.path<=100) && all(a.weights>=0));
            d=annual_blend(x/100,41,[0 1],k);
            assert(max(abs(a.path-100*d.path))<1e-8);
            d=annual_blend(x,41,[0 100],k,.5); assert(d.point_bound<=.5+1e-10);
            assert(isequal(a.weights,d.weights));
            if n<=8, assert(strcmp(a.status,'NO_INTERNAL_VALIDATION')); end
        end
    end
    v=annual_blend(repmat([1 3 79 95],1,9),11,[0 100],4);
    assert(v.relative_loss(end)==0 && v.weights(end)>.9);
    v=annual_blend(1:10,6,[0 100],10);
    assert(isempty(v.validation) && strcmp(v.status,'NO_INTERNAL_VALIDATION'));
    bad={@() annual_blend([1 NaN],3),@() annual_blend(1:4,5,[0 100],1), ...
        @() annual_blend(1:3,2,[0 100],4),@() annual_blend([1 2],2,[0 100],2,-1)};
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
