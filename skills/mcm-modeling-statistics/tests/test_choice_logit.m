function test_choice_logit()
    x=[1 0;1 1;2 0;2 1;3 0;3 1];
    s=[2 2 2]; y=[0 1 0 1 1 0];
    a=choice_logit(x,s,y,.5);
    b=a.beta(2);
    assert(abs(a.beta(1))<1e-12 && abs(3/(1+exp(-b))-2+.5*b)<1e-8);
    z=choice_logit(x,s,[],a.beta);
    assert(max(abs(z.probabilities-a.probabilities))<1e-10);
    v=choice_logit([0;10;200],3,[],100);
    assert(isequal(v.probabilities,[0;0;1]) && all(isfinite(v.log_probabilities)));
    bad={@() choice_logit(x,s,y,0),@() choice_logit(x,[2 4],y),...
        @() choice_logit(x,s,ones(size(y))),@() choice_logit(x,s,y,.5,1e-13,1)};
    for j=1:numel(bad)
        failed=false;
        try
            bad{j}();
        catch e
            failed=strncmp(e.identifier,'choice_logit:',13);
        end
        assert(failed);
    end
    disp('choice_logit passed');
end
