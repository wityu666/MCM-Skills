function test_protected_slots
    x=[6 5 5 4 4 0 2 3];
    g=[1 1 1 2 3 3 4 4];
    for n=1:numel(x)
        items=nchoosek(1:numel(x),n); best=-1; gross=-1;
        for j=1:size(items,1)
            ix=items(j,:); v=sum(x(ix)); m=0;
            for k=1:4
                m=max(m,sum(x(ix(g(ix)==k))));
            end
            if v-m>best || (v-m==best && v>gross)
                best=v-m; gross=v;
            end
        end
        z=protected_slots(x,g,n);
        assert(z.protected==best && z.nominal==gross && sum(x(z.selected+1))==gross);
    end
    d=protected_slots([2 2 2 2],[1 1 2 2],2);
    assert(isequal(d.selected(:)',[0 2]));
    a=protected_slots([3 4],[1 2],0,[false false]);
    assert(isempty(a.selected) && a.nominal==0);
    bad=false;
    try
        protected_slots([2 3],[1 2],2,[true false]);
    catch
        bad=true;
    end
    assert(bad);
end
