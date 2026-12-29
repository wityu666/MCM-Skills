function test_recourse_menu
    y=recourse_menu({[0 2],[5 5];9,[0 1]},[.25 .75]);
    assert(y.evpi==1.75 && y.value==4.25 && y.expected_choices==1 && y.minimax_choices==2);
    assert(isequal(y.recovery_choices{1,2},[1 2]));
    z=recourse_menu({0,[];NaN,1});
    assert(strcmp(z.status,'NO_COMMON_PLAN') && isempty(z.minimax_choices) && isempty(z.expected));
    z=recourse_menu({-4,0;10,[]},[1 0]);
    assert(z.expected_choices==1);
    disp('PASS two-stage finite recourse');
end
