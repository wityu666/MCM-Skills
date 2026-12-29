function test_commuter_path
    for w=0:6
        x=zeros(24,28);
        for j=1:28
            x(:,j)=(1:24)'+90*(mod(w+j-1,7)<5);
        end
        r=commuter_path(x(:),w);
        assert(isequal(r.path,reshape(x(:,1:2),48,1)));
        assert(all(r.support==4) && all(ismember(r.kind_support,[8 20])));
    end
    x=zeros(24,28);
    x(:,1:7:end)=repmat([1 1 2 100],24,1);
    r=commuter_path(x(:),2,0);
    assert(all(r.path(1:24)==1.5) && r.shrink==0);
    a=commuter_path([99;x(:)],2);
    assert(a.history_start==1 && a.origin==672);
    assert(a.mae_penalty_bound<=a.mae_penalty_limit+1e-12);
    x(:,28)=4;
    x(1:6,28)=NaN;
    r=commuter_path(x(:),2);
    assert(r.matched==18);
    x(7,28)=NaN;
    r=commuter_path(x(:),2);
    assert(r.matched==17 && r.adjustment==1);
    x=zeros(672,1);
    x(1:168:end)=NaN;
    bad={@()commuter_path(x,4),@()commuter_path(zeros(671,1),3),...
        @()commuter_path(ones(672,1),7),@()commuter_path(ones(672,1),1,-1),...
        @()commuter_path([-1;ones(672,1)],2)};
    for j=1:numel(bad)
        rejected=false;
        try
            bad{j}();
        catch
            rejected=true;
        end
        assert(rejected);
    end
end
