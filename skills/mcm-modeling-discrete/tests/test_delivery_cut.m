function test_delivery_cut
    a=delivery_cut([8 9],[6 7],[8 1;9 0]);
    assert(~a.feasible && a.shortfall==6 && a.cut==2 && isnan(a.loss_limit));
    b=delivery_cut([8 9],[6 7],[8 8;9 9],1-13/17);
    assert(b.feasible && abs(b.loss_limit-(1-13/17))<1e-12);
    assert(isnan(delivery_cut(0,0,0).loss_limit));
    fprintf('PASS transmitted integer and fractional limits\n');
end
