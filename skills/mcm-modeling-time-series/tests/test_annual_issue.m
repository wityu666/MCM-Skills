function test_annual_issue
    x=0:45; years=1980:2025; d=years+2;
    a=annual_issue(years,x,d,2022,16,20,1990,[0 100],7,1.5);
    assert(strcmp(a.status,'ISSUED') && a.delay==2);
    assert(a.history_start==2001 && a.available_through==2020 && a.latest_release==2022);
    assert(isequal(a.forecasts.cycle(1:8),[36 37 38 39 40 34 35 36]'));
    assert(a.penalties.cycle.maximum>1.5 && all(a.forecasts.mean30==30.5));
    y=x; y(42:46)=[NaN -5 82 NaN 200];
    b=annual_issue(years,y,d,2022,41,20,1990,[0 100],7,1.5);
    for name=a.controlled
        k=name{1}; v=b.forecasts.(k);
        assert(max(abs(v(1:16)-a.forecasts.(k)))<1e-10 && b.penalties.(k).maximum<=1.5+1e-10);
    end
    c=annual_issue(years,x,d,2022,5,20,2002);
    assert(strcmp(c.reason,'SCOPE_BREAK') && isempty(fieldnames(c.forecasts)));
    x(32)=NaN;
    c=annual_issue(years,x,d,2022,5,20,1990); assert(strcmp(c.reason,'MISSING_VALUE'));
    d(32)=2024;
    c=annual_issue(years,x,d,2022,5,20,1990); assert(strcmp(c.reason,'PUBLICATION_GAP'));
    c=annual_issue(years,x,d,1990,5,20,1990); assert(strcmp(c.reason,'SHORT_HISTORY'));
    bad={@()annual_issue([1980 1982],[0 2],[1980 1982],1982,5,2,1980), ...
        @()annual_issue(years,x,d-3,2022,5,20,1990),@()annual_issue(years,x,d,2022,5,0,2000)};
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
