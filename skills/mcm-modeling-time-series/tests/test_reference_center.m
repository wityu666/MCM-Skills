function test_reference_center
    x=reference_center([40 40 20;30 33 20],[0 100],2);
    assert(isequal(x.path,[38;38;20]) && isequal(x.clipped_leads,[1;2]));
    assert(isequal(x.worst_per_step,[8;5;0]) && strcmp(x.status,'SCENARIO'));
    v=reference_center([0 5 10;5 10 0;10 0 5]);
    assert(abs(v.worst_fixed_mae-10/3)<1e-12 && v.mean_step_bound==5);
    for k=0:7
        raw=reshape(mod((1:164)*17+k,21),4,41);
        y=reference_center(raw,[0 20],k);
        z=reference_center(raw(:,1:5),[0 20],k);
        assert(isequal(y.path(1:5),z.path));
        for j=1:41
            trial=0:.5:20; trial=trial(abs(trial-raw(1,j))<=k);
            opt=min(max(abs(bsxfun(@minus,raw(:,j),trial)),[],1));
            assert(y.worst_per_step(j)==opt);
        end
    end
    for q={@()reference_center([1 2]),@()reference_center([1;NaN]), ...
            @()reference_center([1;2],[2 1]),@()reference_center([1;2],[0 3],-1)}
        caught=false;
        try
            q{1}();
        catch
            caught=true;
        end
        assert(caught);
    end
end
