function nameCell = Sortnat_Name(dirpath)
% 返回按照自然排序的文件名

    if (strcmp(dirpath(1).name,'.')) && (strcmp(dirpath(2).name,'..'))
        %% 调整txt名字顺序
        nameCell = cell(size(dirpath,1)-2,1);
        for index = 1:size(dirpath,1)-2
            nameCell{index,1} = dirpath(index+2).name;
        end
        nameCell = sort_nat(nameCell);
    else
        %% 调整txt名字顺序
        nameCell = cell(size(dirpath,1),1);
        for index = 1:size(dirpath,1)
            nameCell{index,1} = dirpath(index).name;
        end
        nameCell = sort_nat(nameCell);
    end
    
end

