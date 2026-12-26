function test_panel_counts()
    v = [1 7 1 1 1 10;1 7 1 2 2 10;1 7 2 1 4 5;1 7 3 1 0 8; ...
         2 7 1 1 1 2;2 7 3 1 4 4];
    a = panel_counts(flipud(v),[1 3],1:3,4,[1 4]);
    assert(a.units==2 && a.numerator==12 && a.denominator==29 && a.recorded_ratio==12/29);
    assert(a.observed_cells==5 && a.missing_cells==1 && a.threshold==4);
    assert(a.dictionary_only==4 && a.expected_only==3 && a.observed_only==2);
    assert(isequal(a.first,[2;3]) && isequal(a.missing{2},2));
    assert(isequal(a.labels,{'first_seen_in_window';'first_seen_after_gap'}));
    assert(strcmp(a.status,'REVIEW'));
    b = panel_counts(v,[1 2],1:3,5);
    assert(isequal(b.labels,{'not_observed_by_end';'unresolved_gap'}));
    assert(all(isnan(b.first)) && ~b.dictionary_checked);
    c = panel_counts([1 1 1 1 0 0],1,1,1);
    assert(isnan(c.recorded_ratio) && c.zero_denominator_cells==1);
    d = panel_counts(v(1:4,:),1,1:3,3);
    assert(strcmp(d.status,'CONSISTENT_ON_OBSERVED_UNITS') && strcmp(d.labels{1},'already_at_entry'));
    bad = {@() panel_counts([v;v(1,:)],1:2,1:3,4), ...
           @() panel_counts([v;1 7 1 3 1 9],1:2,1:3,4), ...
           @() panel_counts([v;1 7 1 3 8 10],1:2,1:3,4), ...
           @() panel_counts(v,1:2,[1 3],4), ...
           @() panel_counts(v,1:2,[2 1 3],4), ...
           @() panel_counts(v,1:2,1:3,NaN), ...
           @() panel_counts(v,1:2,1:3,-1), ...
           @() panel_counts(v,[1 1],1:3,4)};
    for k=1:numel(bad)
        failed = false;
        try
            bad{k}();
        catch err
            failed = strncmp(err.identifier,'panel:',6);
        end
        assert(failed);
    end
    disp('panel_counts passed');
end
