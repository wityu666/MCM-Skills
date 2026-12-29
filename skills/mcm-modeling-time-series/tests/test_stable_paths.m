function test_stable_paths
% Pure MATLAB operations, no model/toolbox downloads.
    a=annual_path(0:2:18,12,[],.4);
    assert(abs(a.mae_penalty_bound-.8)<1e-10 && a.shrink<1);
    assert(a.recent==1 && a.stable==1 && a.trend.short==2);
    b=annual_path(0:20,40,[0,22]);
    assert(max(b.path)==22 && b.path(1)>20);
    d=annual_path(1:7,10);
    assert(strcmp('SHORT_HISTORY',d.status) && all(d.path==7));
    for n=[24,528,700,1344,1647]
        v=mod(7*(0:n-1)+3,24);
        c=hourly_path(v);
        assert(isequal(c.reference,c.path) && c.mae_penalty_bound==0);
        if n>=528
            assert(all(c.analog_start==(n-24*(2:6))'));
            assert(abs(sum(c.weights)-1)<1e-11 && c.starts(end)==n-48);
        end
    end
    c=hourly_path(zeros(1,672));
    assert(max(abs(c.weights-.1))<1e-12 && c.peak_forecast==0);
    v=abs(sin((1:980)/5)+cos((1:980)/37));
    c=hourly_path(v,.2,0);
    assert(all(c.path>=0) && c.mae_penalty_bound<=.2*c.scale+1e-10);
    d=hourly_path(10*v,.2,0);
    assert(max(abs(c.path-d.path/10))<1e-10);
    y=zeros(1,700);
    for gap=2:28
        j=700-24*gap;
        y(j-23:j)=circshift([ones(1,8),zeros(1,16)],[0 gap]);
    end
    c=hourly_path(y);
    assert(isequal(c.analog_start,(700-24*(2:6))'));
    bad={@()hourly_path([1:800,NaN]),@()hourly_path(1:12),@()hourly_path(1:800,1,3), ...
         @()annual_path([2,Inf],2),@()annual_path(2:9,5,[0,1]),@()annual_path(1:10,2.2)};
    for i=1:numel(bad)
        refused=false;
        try
            bad{i}();
        catch
            refused=true;
        end
        assert(refused);
    end
end
