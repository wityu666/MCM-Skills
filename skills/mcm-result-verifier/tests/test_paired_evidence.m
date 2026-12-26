function test_paired_evidence()
    i=(1:12)';
    d=[i min(i,3) i i i+1 ones(12,1) 2*ones(12,1) 1+2*(i>2)];
    v=[13 4 -1 -1 0 0 2 1];
    a=paired_evidence([v;d],0,false);
    assert(abs(a.test.unit_gain-1/3)<1e-13 && abs(a.test.row_gain+2/3)<1e-13);
    assert(a.test.improved==2 && a.test.worse==1 && a.validation.rows==1);
    b=paired_evidence(d,0,true);
    assert(strcmp(b.status,'DESCRIPTIVE_ONLY'));
    c=paired_evidence(zeros(0,8),0,false);
    assert(strcmp(c.status,'NO_TEST_ROWS') && isempty(c.test));
    bad={@() paired_evidence([d;d],0,false),@() paired_evidence([d;v],2,false),...
         @() paired_evidence([1 2 1 2 3 1 0 1],0,false),...
         @() paired_evidence([v;1 4 1 1 2 1 1 0],0,false)};
    for j=1:numel(bad)
        failed=false;
        try
            bad{j}();
        catch err
            failed=strncmp(err.identifier,'compare:',8);
        end
        assert(failed);
    end
    disp('paired_evidence passed');
end
