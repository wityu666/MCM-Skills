function test_phase_bridge()
    a=phase_bridge(repmat([1 4 12 2],1,7),8,4,7,12,.95,.8,3);
    assert(isequal(a.path,repmat([1;4;12;2],2,1)) && a.median_peak==12);
    assert(isequal(a.blocks(:,1),[20;12;4]) && strcmp(a.peak_status,'HISTORICAL_ONLY'));
    a=phase_bridge([3 10 4 3 10 4 3 10 7],2,3,3,2);
    assert(norm(a.path-[3+3*exp(-.5);10+3*exp(-1)])<1e-12 && isnan(a.median_peak));
    x=[1 2 3 4 1 2 3 4 1 2 NaN 4 1 10 9 8 1 2 3 4 1 2 3 4];
    a=phase_bridge([99 99 99 99 99 x],5,4,6,12,.8,.8,2);
    assert(isequal(a.blocks,[21 4;5 4]) && a.dropped==13 && a.rank==2);
    a=phase_bridge([1 10 1 11 1 9 1 12 1 0],2,2,5,20,.95,.6,4,0);
    assert(a.path(1)==0 && a.quantile_peak==10);
    rejected=false;
    try
        phase_bridge(ones(672,1),48,24,28,12,.95,1);
    catch
        rejected=true;
    end
    assert(rejected);
end
