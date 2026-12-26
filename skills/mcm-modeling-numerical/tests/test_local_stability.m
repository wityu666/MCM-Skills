function test_local_stability()
    stable = 'LOCALLY_ASYMPTOTICALLY_STABLE';
    edge = 'INCONCLUSIVE_BOUNDARY';
    for j=1:2
        if j==1
            time = 'continuous';
            target = {stable,'UNSTABLE',edge,stable};
            expect = [2,-0.6,0,0.01];
        else
            time = 'discrete';
            target = {'UNSTABLE',stable,stable,'UNSTABLE'};
            expect = [-1,0.4,0.3,1-hypot(8,0.01)];
        end
        mat = {-2,0.6,[0 -0.7;0.7 0],[-0.01 -8;8 -0.01]};
        for k=1:numel(mat)
            q = local_stability(mat{k},time,1e-14,1e-11);
            assert(strcmp(q.status,target{k}) && abs(q.margin-expect(k))<1e-12);
        end
    end
    J = diag([-1 -5]);
    result = {stable,edge,'UNSTABLE'};
    for i=1:3
        q = local_stability(eye(2)+(0.38+0.01*i)*J,'discrete',0,0);
        assert(strcmp(result{i},q.status));
    end
    q = local_stability(-1,'continuous',0.1,1e-5);
    assert(strcmp(q.status,'RESIDUAL_TOO_LARGE') && isnan(q.margin));
    q = local_stability([-1 1;0 -1],'continuous',0,0);
    assert(strcmp(q.status,'INCONCLUSIVE_NUMERICS'));
    bad = {@() local_stability([1 2],'continuous',0,0), ...
           @() local_stability(1,'unknown',0,0), ...
           @() local_stability(1,'continuous',-1,0), ...
           @() local_stability(NaN,'discrete',0,0), ...
           @() local_stability(1,'discrete',0,0,true)};
    for i=1:numel(bad)
        failed = false;
        try
            bad{i}();
        catch err
            failed = strncmp(err.identifier,'stability:',10);
        end
        assert(failed);
    end
    disp('local_stability passed');
end
