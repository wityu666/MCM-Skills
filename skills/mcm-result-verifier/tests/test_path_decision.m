function test_path_decision
    n=15; h=4;
    units=repmat((1:3)',5,1); groups=mod(units,2);
    t=kron((0:4:16)',ones(3,1)); clocks=[units,groups,t,t,t+h];
    a=ones(n,h); y=2*a; b=zeros(n,h);
    r=path_decision(clocks,y,b,a,h,20,3,true,0,clocks(:,[1 3]));
    assert(strcmp(r.choice,'CANDIDATE') && r.results.path.min_delete_region==1);
    assert(r.results.endpoint.min_without_window==1 && r.origins==5);
    c=a;c(1,end)=-16; g=path_decision(clocks,y,b,c,h,20);
    assert(strcmp(g.choice,'BASELINE') && g.results.endpoint.gain<0 && g.results.path.gain>0);
    k=units==1;
    z=path_decision(clocks(k,:),y(k,:),b(k,:),a(k,:),h,20,3,false);
    assert(strcmp(z.choice,'CANDIDATE'));
    z=path_decision(clocks(k,:),y(k,:),b(k,:),a(k,:),h,20);
    assert(strcmp(z.choice,'BASELINE') && isnan(z.results.path.min_delete_unit));
    z=path_decision(zeros(0,5),zeros(0,h),zeros(0,h),zeros(0,h),h,15);
    assert(strcmp(z.choice,'BASELINE') && isempty(z.results.path));
    c=clocks;c(4,3:5)=[1,1,5]; d=y;d(4,1)=3;
    err={@()path_decision(clocks,y,b,a,h,19),@()path_decision(clocks,y,b,a,h,20,2), ...
         @()path_decision(clocks,y,b,a,h,20,3,false),@()path_decision(c,d,b,a,h,20), ...
         @()path_decision(clocks,y,b,a,h,20,3,true,0,clocks(:,[1,2]))};
    for i=1:numel(err)
        failed=false;
        try
            err{i}();
        catch
            failed=true;
        end
        assert(failed);
    end
end
