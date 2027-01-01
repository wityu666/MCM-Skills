function test_target_checks()
    for u=[-1 -.2 0 .2 1]
        for a=[0 .2]
            for b=[0 .3]
                p=target_checks('coordinate',u,1,a,b);
                f=@(x) .5*(1+b)*x.^2-u*x+a*abs(x);
                assert(p.kkt<1e-13 && f(p.coefficient)<=min(f(-1:.0002:1))+1e-13);
            end
        end
    end
    p=target_checks('coordinate',0,0,0,0);
    assert(isnan(p.coefficient));
    x=[.4 .7 .1 .7 .4 .3];
    for i=0:63
        y=double(bitget(i,1:6));
        p=target_checks('rank',x,y);
        d=bsxfun(@minus,x(y==1)',x(y==0));
        assert(p.pairs==numel(d) && p.wins==nnz(d(:)>0) && p.ties==nnz(d(:)==0));
        if isempty(d),assert(isnan(p.probability));end
    end
    x=[1 2 2;2 2 3;1 1 2];
    y=2*x+bsxfun(@plus,(1:3)',[2 3 4]);
    a=target_checks('within',x,y);
    assert(abs(a.slope-2)<1e-13 && max(abs(sum(a.within_y,1)))<1e-13);
    a=target_checks('within',ones(2),eye(2));
    assert(isnan(a.slope));
    w=[0 1 0;.5 0 .5;0 1 0];
    a=target_checks('spatial',w,[2;0;0],.2);
    assert(max(abs(a.response-[49;5;1]/24))<1e-13 && a.residual<1e-13);
    a=target_checks('lags',110,[.1 0 -.2],1);
    assert(a.df==2 && abs(a.statistic-110*112*(.01/109+.04/107))<1e-12);
    invalid={@()target_checks('rank',[1 2],[2 1]),@()target_checks('within',ones(1,2),ones(1,2)), ...
        @()target_checks('spatial',w,[1 2 3],1),@()target_checks('spatial',w,[2 3 4],1-1e-12), ...
        @()target_checks('lags',50,.2,1),@()target_checks('coordinate',2,0,0,0), ...
        @()target_checks('coordinate',1,1,-1,0),@()target_checks('bad',1,1)};
    for j=1:numel(invalid)
        failed=false;
        try
            invalid{j}();
        catch
            failed=true;
        end
        assert(failed);
    end
end
