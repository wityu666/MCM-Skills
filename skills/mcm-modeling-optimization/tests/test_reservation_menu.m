function test_reservation_menu()
    c=[40 10 50 20 45 80];
    r=reservation_menu(1,[.5 2 0 0 0 0;.5 2 1 0 0 0],c);
    t=reservation_menu(1,[1 2 .5 0 0 0],c);
    assert(r.mean(2,4)==.5 && t.mean(2,4)==.25);
    r=reservation_menu(1,[1 5 1 1 2 1],c);
    assert(isequal(r.mean(5,:),[5 1 4 1 2 1 1 -25]));
    r=reservation_menu(3,[1 0 .5 .5 0 0],c);
    assert(isequal(r.mean,[zeros(1,7),-50]));
    failed=false;
    try
        reservation_menu(1,[.9 2 .5 0 0 0],c);
    catch e
        failed=strcmp(e.identifier,'reservation_menu:states');
    end
    assert(failed);
    disp('reservation_menu passed');
end
